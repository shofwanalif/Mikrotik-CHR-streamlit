# Lab06 - MikroTik SSH Monitor

Folder ini berisi aplikasi Streamlit untuk memonitor perangkat MikroTik melalui SSH menggunakan `paramiko`.

Aplikasi dapat digunakan untuk MikroTik fisik maupun MikroTik virtual, misalnya MikroTik CHR (Cloud Hosted Router) yang dijalankan di VirtualBox, VMware, GNS3, EVE-NG, atau platform virtualisasi lainnya.

## File

- `lab06_ssh_npm.py`: aplikasi web Streamlit untuk live monitor resource MikroTik dan menjalankan perintah SSH.

## Fitur

- Koneksi SSH ke MikroTik menggunakan host, port, username, dan password dari sidebar.
- Live monitor `/system resource print` untuk melihat board, version, uptime, CPU, memory, dan storage.
- Grafik riwayat CPU dan memory usage.
- Daftar interface dari perintah `/interface print`.
- SSH Command Runner untuk menjalankan perintah MikroTik secara manual.
- Shortcut perintah umum seperti interface, IP address, route, ARP, DHCP leases, firewall, log, dan system resource.
- History output perintah SSH selama sesi aplikasi berjalan.

## Instalasi

Pastikan Python sudah terpasang, lalu install dependensi:

```pwsh
pip install streamlit paramiko pandas
```

Atau jika `requirements.txt` sudah diperbarui:

```pwsh
pip install -r requirements.txt
```

## Menjalankan Aplikasi

Jalankan aplikasi dengan perintah:

```pwsh
streamlit run lab06_ssh_npm.py
```

Setelah aplikasi terbuka di browser:

1. Isi `Host / IP`, `SSH Port`, `Username`, dan `Password` di sidebar.
2. Tekan `Mulai Monitor` untuk menjalankan live monitor.
3. Buka tab `SSH Command` untuk menjalankan perintah MikroTik secara manual.

## Catatan

- Script menggunakan `paramiko.AutoAddPolicy()` sehingga host key SSH akan otomatis diterima. Ini praktis untuk praktikum, tetapi tidak disarankan untuk lingkungan produksi.
- Koneksi SSH menggunakan password dan `allow_agent=False`.
- Pastikan service SSH aktif di MikroTik dan perangkat dapat dijangkau dari komputer yang menjalankan aplikasi.
- Jika menggunakan MikroTik CHR atau MikroTik virtual lainnya, pastikan mode network VM sudah sesuai, misalnya bridged adapter, host-only adapter, atau NAT dengan port forwarding agar IP dan port SSH MikroTik dapat diakses.
