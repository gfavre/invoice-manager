FROM node:10-stretch-slim as client-builder

WORKDIR /app
COPY ./package.json /app
RUN npm install && npm cache clean --force
COPY . /app
RUN npm run build

# Python build stage
# bookworm (Debian 12) rather than the EOL buster (Debian 10): still current, and required
# for `playwright install --with-deps` to work (Playwright doesn't support buster).
FROM python:3.10-slim-bookworm

ENV PYTHONUNBUFFERED 1
# Install Playwright's browser inside the package itself (PLAYWRIGHT_BROWSERS_PATH=0)
# rather than in root's home cache, so the non-root `django` user can read it at runtime.
ENV PLAYWRIGHT_BROWSERS_PATH=0

RUN apt-get update \
  # dependencies for building Python packages
  && apt-get install -y build-essential \
  # psycopg2 dependencies
  && apt-get install -y libpq-dev \
  # lxml dependencies (transitively required by zeep)
  && apt-get install -y libxml2-dev libxslt1-dev zlib1g-dev \
  # Translations dependencies
  && apt-get install -y gettext \
  # cleaning up unused files
  && apt-get purge -y --auto-remove -o APT::AutoRemove::RecommendsImportant=false \
  && rm -rf /var/lib/apt/lists/*

RUN addgroup --system django \
    && adduser --system --ingroup django django

# Requirements are installed here to ensure they will be cached.
COPY ./requirements /requirements
RUN pip install --no-cache-dir -r /requirements/production.txt \
    && rm -rf /requirements \
    && playwright install --with-deps chromium

COPY --chown=django:django ./compose/production/django/entrypoint /entrypoint
RUN sed -i 's/\r$//g' /entrypoint
RUN chmod +x /entrypoint


COPY --chown=django:django ./compose/production/django/start /start
RUN sed -i 's/\r$//g' /start
RUN chmod +x /start
COPY --chown=django:django ./compose/production/django/celery/worker/start /start-celeryworker
RUN sed -i 's/\r$//g' /start-celeryworker
RUN chmod +x /start-celeryworker


COPY --chown=django:django ./compose/production/django/celery/beat/start /start-celerybeat
RUN sed -i 's/\r$//g' /start-celerybeat
RUN chmod +x /start-celerybeat


COPY ./compose/production/django/celery/flower/start /start-flower
RUN sed -i 's/\r$//g' /start-flower
RUN chmod +x /start-flower
COPY --from=client-builder --chown=django:django /app /app


USER django

WORKDIR /app

ENTRYPOINT ["/entrypoint"]
