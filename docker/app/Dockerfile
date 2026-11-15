# ADAPT-Vision AI uygulama imajı (API ve ajan süreci aynı imajı kullanır).
#
# 1. aşama: arayüz (Muayene + Ajanlar) Node ile derlenir.
# 2. aşama: Python 3.12 + uv; bağımlılıklar uv.lock'tan birebir kurulur (CPU torch).
#           MobileNetV3-Small ağırlıkları derleme sırasında indirilir ve SHA-256 ile doğrulanır.
#
# Veri seti imaja GİRMEZ; çalışma anında salt-okunur bağlanır (compose.yaml).

FROM node:24.15.0-alpine AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
COPY configs/office/layout.json /configs/office/layout.json
RUN npm run build

FROM python:3.12.7-slim-bookworm AS app
COPY --from=ghcr.io/astral-sh/uv:0.11.8 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    TORCH_HOME=/opt/torch
WORKDIR /app

# Önce yalnız bağımlılıklar (kod değişince bu katman yeniden kurulmaz).
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# Model ağırlıkları: imaja gömülür ve parmak izi doğrulanır (CPU pilot raporundaki değer).
RUN python -c "from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights as W; mobilenet_v3_small(weights=W.IMAGENET1K_V1)" \
 && echo "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f  /opt/torch/hub/checkpoints/mobilenet_v3_small-047dcff4.pth" | sha256sum -c -

COPY src/ src/
COPY configs/ configs/
COPY migrations/ migrations/
COPY alembic.ini ./
RUN uv sync --frozen --no-dev
COPY --from=ui /ui/dist frontend/dist

EXPOSE 8000
CMD ["adapt", "serve"]
