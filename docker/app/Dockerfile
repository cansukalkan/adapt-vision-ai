# ADAPT-Vision AI imajları (PB-49): API ve ajan süreci artık AYRI imajlardır.
#
#   --target api     → adapt-vision-api     : FastAPI + arayüz + şema kurulumu. torch YOK (küçük).
#   --target worker  → adapt-vision-worker  : ajan süreci; MobileNetV3 için CPU torch + ağırlıklar.
#
# 1. aşama: arayüz (Muayene + Ajanlar + Deneyler) Node ile derlenir (yalnız API imajına girer).
# 2. aşama: Python 3.12 + uv; bağımlılıklar uv.lock'tan birebir kurulur.
#           torch "vision" bağımlılık grubundadır; API imajı bu grubu kurmaz.
#
# Veri seti imaja GİRMEZ; çalışma anında salt-okunur bağlanır (compose.yaml).

FROM node:24.15.0-alpine AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
COPY configs/office/layout.json /configs/office/layout.json
RUN npm run build

FROM python:3.12.7-slim-bookworm AS base
COPY --from=ghcr.io/astral-sh/uv:0.11.8 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    TORCH_HOME=/opt/torch
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./

# ---------------------------------------------------------------- API (torch'suz)
FROM base AS api
RUN uv sync --frozen --no-default-groups --no-install-project
COPY src/ src/
COPY configs/ configs/
COPY contracts/ contracts/
COPY migrations/ migrations/
COPY alembic.ini ./
# Derleme anında: torch YOK ve API'nin kullandığı her modül içe aktarılabiliyor (eksik bağımlılık
# çalışma anında değil, burada yakalanır).
RUN uv sync --frozen --no-default-groups \
 && python -c "import importlib.util as u, sys; sys.exit(1 if u.find_spec('torch') else 0)" \
 && python -c "import adapt_vision.interfaces.api, adapt_vision.interfaces.cli, adapt_vision.interfaces.mcp_server, adapt_vision.agents.judge, adapt_vision.evidence.cache; import adapt_vision.domain.contracts as c; c.generate()"
COPY --from=ui /ui/dist frontend/dist
EXPOSE 8000
CMD ["adapt", "serve"]

# ---------------------------------------------------------------- Worker (torch'lu)
FROM base AS worker
RUN uv sync --frozen --no-default-groups --group vision --no-install-project
# Model ağırlıkları: imaja gömülür ve parmak izi doğrulanır (CPU pilot raporundaki değer).
RUN python -c "from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights as W; mobilenet_v3_small(weights=W.IMAGENET1K_V1)" \
 && echo "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f  /opt/torch/hub/checkpoints/mobilenet_v3_small-047dcff4.pth" | sha256sum -c -
# v3 (DEC-010): WideResNet-50-2 ağırlıkları, aynı biçimde gömülür ve doğrulanır.
RUN python -c "from torchvision.models import wide_resnet50_2, Wide_ResNet50_2_Weights as W; wide_resnet50_2(weights=W.IMAGENET1K_V1)" \
 && echo "95faca4d11227dddf8633dbb5ff6c8a9003c1aa5b8945c73834b8007b10950b8  /opt/torch/hub/checkpoints/wide_resnet50_2-95faca4d.pth" | sha256sum -c -
COPY src/ src/
COPY configs/ configs/
COPY contracts/ contracts/
COPY migrations/ migrations/
COPY alembic.ini ./
RUN uv sync --frozen --no-default-groups --group vision \
 && python -c "import adapt_vision.execution.worker, adapt_vision.agents.pipeline, adapt_vision.vision.patchcore_case, adapt_vision.interfaces.cli"
CMD ["adapt", "worker"]
