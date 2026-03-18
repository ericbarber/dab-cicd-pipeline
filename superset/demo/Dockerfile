FROM apache/superset:4.0.2

USER root
COPY superset/superset_config.py /app/pythonpath/superset_config.py
COPY superset/bigeye_bootstrap_v2_import /app/superset_bigeye_v2
COPY superset/demo/bootstrap.sh /app/bootstrap.sh
RUN chmod +x /app/bootstrap.sh
USER superset

CMD ["/app/bootstrap.sh"]
