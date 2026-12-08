FROM python:3.13-alpine

WORKDIR /app

# Install uv (fast Python package installer)
RUN pip install --no-cache-dir uv

# Copy dependencies and install
COPY pyproject.toml .
RUN uv pip install --system --no-cache -e .

# Copy source code
COPY src/ src/
COPY static/ static/
COPY .config/ .config/

# Create necessary directories
RUN mkdir -p .logs/

# Create non-root user for security
RUN adduser -D -u 1000 deliverx_user && chown -R deliverx_user:deliverx_user /app
USER deliverx_user

# Run the bot
CMD ["python", "-m", "src.bot"]