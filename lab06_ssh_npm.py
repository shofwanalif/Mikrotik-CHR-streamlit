#!/usr/bin/env python3
# praktikum6_ssh_streamlit.py
# Praktikum 6 - MikroTik SSH Monitor + SSH Command Runner dengan Streamlit

import streamlit as st
import paramiko
import time
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="MikroTik Monitor",
    layout="wide",
)

# ─── HELPERS ───────────────────────────────────────────────────────────────────

def run_ssh(host, port, username, password, command, timeout=10):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        hostname=host, port=port,
        username=username, password=password,
        timeout=timeout, allow_agent=False
    )
    try:
        stdin, stdout, stderr = client.exec_command(command)
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')
        return out, err
    finally:
        client.close()


def parse_resource(output: str) -> dict:
    data = {}
    for line in output.splitlines():
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        data[key.strip()] = value.strip()
    return data


def parse_interface_print(output: str) -> list:
    rows = []
    for line in output.splitlines():
        line = line.strip()
        if not line or not line[0].isdigit():
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        rows.append({
            "#":     parts[0],
            "Flags": parts[1] if len(parts) > 1 else "",
            "Name":  parts[2] if len(parts) > 2 else "",
            "Type":  parts[3] if len(parts) > 3 else "",
            "MTU":   parts[4] if len(parts) > 4 else "",
        })
    return rows


def bytes_to_mb(val_str: str) -> float:
    val_str = val_str.upper().replace(' ', '')
    try:
        if 'GIB' in val_str:
            return float(val_str.replace('GIB', '')) * 1024
        if 'MIB' in val_str:
            return float(val_str.replace('MIB', ''))
        if 'KIB' in val_str:
            return float(val_str.replace('KIB', '')) / 1024
        return float(val_str)
    except ValueError:
        return 0.0


# ─── SIDEBAR ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🔌 MikroTik Monitor")
    st.divider()

    host     = st.text_input("Host / IP",  value="192.168.236.131")
    port     = st.number_input("SSH Port", value=22, min_value=1, max_value=65535)
    username = st.text_input("Username",)
    password = st.text_input("Password",   type="password",)

    st.divider()
    st.caption("Pengaturan Live Monitor")
    interval  = st.slider("Refresh (detik)", min_value=2, max_value=60, value=5)
    start_btn = st.button("Mulai Monitor", use_container_width=True, type="primary")
    stop_btn  = st.button("Stop Monitor",  use_container_width=True)

if stop_btn:
    st.session_state["running"] = False
if start_btn:
    st.session_state["running"] = True
    st.session_state["cpu_history"]  = []
    st.session_state["mem_history"]  = []
    st.session_state["time_history"] = []

# ─── TABS ──────────────────────────────────────────────────────────────────────

tab_monitor, tab_ssh = st.tabs(["Live Monitor", "SSH Command"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — LIVE MONITOR
# ══════════════════════════════════════════════════════════════════════════════

with tab_monitor:
    st.title("MikroTik Live Resource Monitor")

    if not st.session_state.get("running"):
        # pakai st.info saja, TANPA st.stop() supaya tab SSH tetap dirender
        st.info("Atur koneksi di sidebar lalu tekan **Mulai Monitor**.")
    else:
        status_ph = st.empty()
        info_ph   = st.empty()
        chart_ph  = st.empty()
        iface_ph  = st.empty()

        if "cpu_history"  not in st.session_state: st.session_state["cpu_history"]  = []
        if "mem_history"  not in st.session_state: st.session_state["mem_history"]  = []
        if "time_history" not in st.session_state: st.session_state["time_history"] = []

        MAX_HISTORY = 30

        while st.session_state.get("running"):
            try:
                out_res, _ = run_ssh(host, port, username, password, "/system resource print")
                info = parse_resource(out_res)

                cpu_load  = int(info.get("cpu-load", "0").replace('%', ''))
                free_mem  = bytes_to_mb(info.get("free-memory",  "0MiB"))
                total_mem = bytes_to_mb(info.get("total-memory", "1MiB"))
                used_mem  = total_mem - free_mem
                mem_pct   = round(used_mem / total_mem * 100, 1) if total_mem else 0

                now = datetime.now().strftime("%H:%M:%S")
                st.session_state["cpu_history"].append(cpu_load)
                st.session_state["mem_history"].append(mem_pct)
                st.session_state["time_history"].append(now)

                for key in ("cpu_history", "mem_history", "time_history"):
                    if len(st.session_state[key]) > MAX_HISTORY:
                        st.session_state[key] = st.session_state[key][-MAX_HISTORY:]

                out_iface, _ = run_ssh(host, port, username, password, "/interface print")
                iface_rows = parse_interface_print(out_iface)

                status_ph.success(f"Terhubung — update terakhir: {now}")

                with info_ph.container():
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("Board",   info.get("board-name", "-"))
                    col2.metric("Version", info.get("version", "-"))
                    col3.metric("Uptime",  info.get("uptime", "-"))
                    col4.metric("CPU",    f"{cpu_load} %", delta=f"mem {mem_pct} %")

                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Free Mem",  info.get("free-memory", "-"))
                    c2.metric("Total Mem", info.get("total-memory", "-"))
                    c3.metric("Free HDD",  info.get("free-hdd-space", "-"))
                    c4.metric("Total HDD", info.get("total-hdd-space", "-"))

                with chart_ph.container():
                    st.subheader("Grafik CPU & Memory (% beban)")
                    df = pd.DataFrame({
                        "CPU Load (%)":    st.session_state["cpu_history"],
                        "Memory Used (%)": st.session_state["mem_history"],
                    }, index=st.session_state["time_history"])
                    st.line_chart(df, use_container_width=True)

                with iface_ph.container():
                    st.subheader("Interface List")
                    if iface_rows:
                        st.dataframe(pd.DataFrame(iface_rows), use_container_width=True, hide_index=True)
                    else:
                        st.caption("Tidak ada interface yang terbaca.")

            except Exception as e:
                status_ph.error(f"Gagal terhubung: {e}")

            time.sleep(interval)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — SSH COMMAND RUNNER
# ══════════════════════════════════════════════════════════════════════════════

with tab_ssh:
    st.title("SSH Command Runner")
    st.caption("Kirim perintah arbitrary ke MikroTik dan lihat output-nya langsung.")

    QUICK_CMDS = {
        "-- Pilih shortcut --":   "",
        "Interface Print":        "/interface print",
        "IP Address Print":       "/ip address print",
        "IP Route Print":         "/ip route print",
        "ARP Table":              "/ip arp print",
        "DHCP Leases":            "/ip dhcp-server lease print",
        "System Resource":        "/system resource print",
        "System Identity":        "/system identity print",
        "Firewall Filter Rules":  "/ip firewall filter print",
        "Log Print (last 20)":    "/log print count-max=20",
    }

    selected = st.selectbox("Quick Commands", options=list(QUICK_CMDS.keys()))
    command  = st.text_input(
        "Perintah SSH",
        value=QUICK_CMDS[selected] if selected != "-- Pilih shortcut --" else "",
        placeholder="/ip address print",
    )

    col_run, col_clear = st.columns([1, 5])
    run_cmd   = col_run.button("Jalankan", type="primary")
    clear_btn = col_clear.button("Hapus History")

    if clear_btn:
        st.session_state["cmd_history"] = []

    if "cmd_history" not in st.session_state:
        st.session_state["cmd_history"] = []

    if run_cmd and command.strip():
        ts = datetime.now().strftime("%H:%M:%S")
        try:
            out, err = run_ssh(host, port, username, password, command.strip())
            st.session_state["cmd_history"].insert(0, {
                "time": ts, "cmd": command.strip(),
                "out": out, "err": err, "ok": True,
            })
        except Exception as e:
            st.session_state["cmd_history"].insert(0, {
                "time": ts, "cmd": command.strip(),
                "out": "", "err": str(e), "ok": False,
            })

    for entry in st.session_state["cmd_history"]:
        label = f"[{entry['time']}]  `{entry['cmd']}`"
        with st.expander(label, expanded=(st.session_state["cmd_history"].index(entry) == 0)):
            if entry["ok"]:
                if entry["out"]:
                    st.code(entry["out"], language="bash")
                if entry["err"]:
                    st.warning(entry["err"])
            else:
                st.error(f"Error: {entry['err']}")