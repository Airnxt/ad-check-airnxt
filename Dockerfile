FROM python:3.11-slim

# Install system dependencies for py-zerox (ghostscript + graphicsmagick)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ghostscript \
    graphicsmagick \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy and install Python deps
COPY pyproject.toml .
COPY ad_check/ ad_check/
COPY cli.py .
COPY app.py .

RUN pip install --no-cache-dir .

# Streamlit config
RUN mkdir -p ~/.streamlit
RUN echo '[server]\nheadless = true\nport = 8501\n' > ~/.streamlit/config.toml

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.headless=true"]
