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

import json
from collections.abc import Callable, Mapping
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
