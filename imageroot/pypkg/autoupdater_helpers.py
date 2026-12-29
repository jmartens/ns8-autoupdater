import agent


def sync_smtp_env(mail_module: str) -> None:
    rdb = agent.redis_connect(use_replica=True)
    smtp_env = {
        "SMTP_HOST": "127.0.0.1",
        "SMTP_PORT": "25",
        "SMTP_TLS": "0",
        "SMTP_USER": "",
        "SMTP_PASS": "",
    }

    if mail_module == "smarthost":
        sh = agent.get_smarthost_settings(rdb)
        if sh.get("enabled") and sh.get("host"):
            smtp_env["SMTP_HOST"] = sh["host"]
            smtp_env["SMTP_PORT"] = str(sh.get("port", 25))
            smtp_env["SMTP_TLS"] = "1" if sh.get("tls") else "0"
            smtp_env["SMTP_USER"] = sh.get("username", "")
            smtp_env["SMTP_PASS"] = sh.get("password", "")
    else:
        srv = rdb.hgetall(f"module/{mail_module}/srv/tcp/submission")
        if srv.get("host") and srv.get("port"):
            smtp_env["SMTP_HOST"] = srv["host"]
            smtp_env["SMTP_PORT"] = str(srv["port"])

    agent.write_envfile("smtp.env", smtp_env)
