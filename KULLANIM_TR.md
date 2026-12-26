# Hızlı kullanım (Türkçe)

Ayrıntılar README.md'de (İngilizce, GitHub için). Kısa sıra:

1. **Kur:** `copy .env.example .env` → `.env` içinde `POSTGRES_PASSWORD` ve `JWT_SECRET`'ı değiştir → `docker compose up -d --build`
2. **İstemci araçları:** `python -m venv .venv` → `.venv\Scripts\activate` → `pip install -r requirements-client.txt`
3. **Pilot (dizüstü, ~12 dk):** `python scripts/run_load_tests.py --pilot --host https://localhost`
4. **Hızlı ST8 kontrolü + tüm güvenlik testleri:** `python scripts/run_security_tests.py --host https://localhost --label pilot`
5. **Grafik ve tablolar:** `python analysis/analyze.py --label pilot` → `results/report/pilot/`

Azure'da aynı komutlar `--host https://<vm-dns> --remote azureuser@<vm-dns> --label azure` ile çalışır
(README bölüm 2 ve 3). Rapor görselleri: `results/report/azure/figures/*.png` (300 dpi) ve `.svg`.

Seed hesapları: `admin01–10`, `editor01–50`, `viewer01–40`, şifre `Passw0rd!`.
Sürüm değiştirmek: `.env` içinde `RBAC_VERSION=V0|V1|V2|V3` veya `python scripts/rbacctl.py set-version V3`.
