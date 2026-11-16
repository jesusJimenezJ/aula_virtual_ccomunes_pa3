FROM frappe/bench:latest

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends libatk-bridge2.0-0t64 \
    && rm -rf /var/lib/apt/lists/*

USER frappe
