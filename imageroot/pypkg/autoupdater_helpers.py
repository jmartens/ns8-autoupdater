import os
import subprocess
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

def get_cluster_role(rdb, local_node_id: str | None = None) -> tuple[bool, str]:
    """Return (is_leader, leader_node_id) safely across leader promotions."""
    if local_node_id is None:
        local_node_id = os.environ.get("NODE_ID", "")

    leader_node_id = rdb.hget("cluster/environment", "NODE_ID") or ""
    if leader_node_id:
        return (bool(local_node_id) and local_node_id == leader_node_id, leader_node_id)

    is_cluster_active = (
        subprocess.run(["systemctl", "is-active", "--quiet", "cluster.service"]).returncode == 0
    )
    return (is_cluster_active, local_node_id if is_cluster_active else "")

def is_leader_managing_cluster(rdb, leader_node_id: str) -> bool:
    """Return True if an autoupdater instance on the active leader manages all_nodes."""
    if not leader_node_id:
        return False
    for key in rdb.scan_iter("module/autoupdater*/environment"):
        env = rdb.hgetall(key)
        if (
            env.get("NODE_ID") == leader_node_id
            and env.get("NS8_UPDATES") == "True"
            and env.get("NS8_UPDATE_SCOPE", "all_nodes") == "all_nodes"
        ):
            return True
    return False
