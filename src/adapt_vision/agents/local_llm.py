"""Yerel açık ağırlıklı LLM istemcisi (ADR-012; ADR-005 `LLMClient` arayüzü).

Ajanlar ücretli bir API yerine Colab GPU'sunda yerel olarak çalışan açık ağırlıklı bir model
kullanır. Seçilen model `Qwen/Qwen2.5-7B-Instruct`'tur (Apache-2.0). T4'e sığması için 4-bit nf4
olarak yüklenir. Veri hiçbir üçüncü tarafa gitmez.

- **Çözümleme:** açgözlü (`do_sample=False`) ve deterministiktir; aynı girdi aynı yanıtı verir.
- **Şema:** sunucu tarafı kısıtlı çözümleme yoktur. JSON şeması kullanıcı mesajına eklenir;
  yanıttaki JSON metinden ayıklanır. Doğrulama ve bir düzeltme denemesi `LLMGateway`'dedir;
  yine olmazsa kural fallback devreye girer.
- **Token:** sayım modelin kendi tokenizer'ıyla yapılır.
- **Sürüm:** model revizyonu (Hub commit SHA'sı) yüklemede sabitlenir ve `revision` alanında
  tutulur; deney kaydına yazılır.
- **Bağımlılık:** `torch`, `transformers`, `accelerate` ve `bitsandbytes` yalnız yükleme anında
  içe aktarılır. Testler `generate` ile sahte üretici verir.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from adapt_vision.agents.llm import LLMError, LLMErrorKind, LLMResponse
from adapt_vision.domain.agents import LLMUsage

Generate = Callable[[str, str, int], tuple[str, int, int]]
SCHEMA_INSTRUCTION = ("\n\nYanıtı yalnız aşağıdaki JSON şemasına uyan tek bir JSON nesnesi olarak "
                      "ver; açıklama ekleme.\nJSON şeması:\n{schema}")


def extract_json(text: str) -> str:
    """Metindeki ilk `{` ile son `}` arasını döndürür; yoksa metni olduğu gibi bırakır."""
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if 0 <= start < end else text.strip()


class LocalHFClient:
    def __init__(self, *, model_name: str, revision: str | None = None,
                 quantize_4bit: bool = True, generate: Generate | None = None) -> None:
        self.model_name = model_name
        self.revision = revision
        self.quantize_4bit = quantize_4bit
        self.precision: str | None = None
        self._generate = generate

    def _load(self) -> Generate:
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        revision = self.revision or model_info(self.model_name).sha
        kwargs: dict[str, Any] = {"revision": revision, "device_map": "auto"}
        cuda = torch.cuda.is_available()
        if self.quantize_4bit and cuda:
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16)
            self.precision = "nf4"
        else:  # CUDA yoksa (yerel CPU) 4-bit yok: bfloat16; aynı tokenizer, aynı token sayımı
            kwargs["dtype"] = torch.float16 if cuda else torch.bfloat16
            self.precision = "float16" if cuda else "bfloat16-cpu"
        tokenizer = AutoTokenizer.from_pretrained(self.model_name, revision=revision)
        model = AutoModelForCausalLM.from_pretrained(self.model_name, **kwargs)
        model.eval()
        self.revision = revision

        def generate(system: str, user: str, max_tokens: int) -> tuple[str, int, int]:
            messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
            text = tokenizer.apply_chat_template(messages, tokenize=False,
                                                 add_generation_prompt=True)
            inputs = tokenizer([text], return_tensors="pt").to(model.device)
            with torch.no_grad():
                output = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False)
            new_tokens = output[0][inputs.input_ids.shape[1]:]
            reply = tokenizer.decode(new_tokens, skip_special_tokens=True)
            return reply, int(inputs.input_ids.shape[1]), int(new_tokens.shape[0])

        return generate

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        if model != self.model_name:
            raise LLMError(LLMErrorKind.FATAL, f"yerel istemci yalnız {self.model_name} sunar")
        if self._generate is None:
            self._generate = self._load()
        prompt = user + SCHEMA_INSTRUCTION.format(
            schema=json.dumps(dict(schema), ensure_ascii=False, sort_keys=True))
        try:
            text, n_in, n_out = self._generate(system, prompt, max_tokens)
        except RuntimeError as exc:
            raise LLMError(LLMErrorKind.FATAL, type(exc).__name__) from exc
        return LLMResponse(extract_json(text), LLMUsage(input_tokens=n_in, output_tokens=n_out),
                           self.model_name, "end_turn")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class LlamaCppClient:
    """CPU'da llama.cpp ile GGUF model (DEC-006; ADR-005 `LLMClient` arayüzü).

    - **Şema:** yanıt, JSON şemasından türetilen dilbilgisiyle kısıtlanır
      (`response_format` + `schema`). Model şema dışı token üretemez. Doğrulama ve düzeltme
      denemesi yine `LLMGateway`'dedir.
    - **Çözümleme:** `temperature=0`, sabit seed; deterministiktir.
    - **Sürüm:** `revision`, GGUF dosyasının SHA-256'sıdır. Yüklemede doğrulanır; eşleşmezse
      model kullanılmaz.
    - **Token:** sayım modelin kendi tokenizer'ıyla yapılır (`usage`).
    """

    def __init__(self, *, model_name: str, model_path: Path, revision: str | None = None,
                 n_ctx: int = 4096, n_threads: int | None = None, llama: Any = None) -> None:
        self.model_name = model_name
        self.model_path = model_path
        self.revision = revision
        self.n_ctx, self.n_threads = n_ctx, n_threads
        self.precision = "gguf-q4_k_m-cpu"
        self._llama = llama

    def _load(self) -> Any:
        from llama_cpp import Llama

        actual = sha256_of(self.model_path)
        if self.revision is not None and actual != self.revision:
            raise LLMError(LLMErrorKind.FATAL, "GGUF dosyası sabitlenen sürümle eşleşmiyor")
        self.revision = actual
        return Llama(model_path=str(self.model_path), n_ctx=self.n_ctx,
                     n_threads=self.n_threads, seed=0, verbose=False)

    def complete(self, *, model: str, system: str, user: str, schema: Mapping[str, Any],
                 max_tokens: int, effort: str) -> LLMResponse:
        if model != self.model_name:
            raise LLMError(LLMErrorKind.FATAL, f"yerel istemci yalnız {self.model_name} sunar")
        if self._llama is None:
            self._llama = self._load()
        prompt = user + SCHEMA_INSTRUCTION.format(
            schema=json.dumps(dict(schema), ensure_ascii=False, sort_keys=True))
        try:
            out = self._llama.create_chat_completion(
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": prompt}],
                response_format={"type": "json_object", "schema": dict(schema)},
                temperature=0.0, max_tokens=max_tokens, seed=0)
        except (RuntimeError, ValueError) as exc:
            raise LLMError(LLMErrorKind.FATAL, type(exc).__name__) from exc
        choice = out["choices"][0]
        usage = out.get("usage", {})
        stop = "max_tokens" if choice.get("finish_reason") == "length" else "end_turn"
        return LLMResponse(extract_json(choice["message"]["content"] or ""),
                           LLMUsage(input_tokens=int(usage.get("prompt_tokens", 0)),
                                    output_tokens=int(usage.get("completion_tokens", 0))),
                           self.model_name, stop)
