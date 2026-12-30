# 🛡️ BantayMensahe prototype

An explainable multilingual scam message detector for Cebuano, Tagalog, and English.
It runs on one laptop and serves phones on the same Wi-Fi network over HTTPS.

```
Phone (Wi-Fi) --HTTPS 443--> Nginx --HTTP 8000--> FastAPI app --5432--> PostgreSQL
                              (only these ports are open on the laptop: 80 -> redirect, 443)
```

## 🧭 Contents

1. [Folder map](#folder-map)
2. Setup: [Install](#step-1) → [Train](#step-2) → [Configure](#step-3) → [Start](#step-4) → [Firewall](#step-5) → [Test](#step-6)
3. [Stop](#stop)
4. [Git: what not to commit](#git-safety)
5. [Troubleshooting](#troubleshooting)
6. [Privacy](#privacy)
7. [Data credit](#data-credit)

> 💡 Run every command from the project folder (the one with this README) unless a step says otherwise.

<a id="folder-map"></a>
## 📁 Folder map

| Folder | What is inside |
|---|---|
| `app/` | Web app and REST API (`main.py`), PII masking (`masking.py`), warning-sign rules and advice (`indicators.py`), model loading (`model.py`), database tables (`db.py`), web page in NiceGUI (`ui.py`), font (`static/`) |
| `train/` | `train.py` (TF-IDF models and rules baseline), `transformer_colab.ipynb` (XLM-RoBERTa in Google Colab; future work, not used in the paper) |
| `deploy/` | `docker-compose.yml`, `nginx/nginx.conf`, `.env.example`, `make-cert.sh`, firewall scripts |
| `tests/` | `test_app.py` (unit and API tests), `load_test.py` (response time and throughput) |
| `data/` | Put `messages.csv` here (not shared, not committed) |
| `results/` | Training and test outputs for the paper |

<a id="step-1"></a>
## 📦 Step 1. Install on the laptop

1. Install **Docker Desktop** (Windows or macOS) or Docker Engine (Linux), and **Python 3.12 or newer**.
2. Open a terminal in this folder, then create and activate a virtual environment:
   ```
   python -m venv .venv
   ```
   - Windows PowerShell: `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`

   Then install the packages:
   ```
   python -m pip install -r requirements.txt
   ```
   Activate `.venv` again each time you open a new terminal. Never commit `.venv/`: anyone can rebuild it from `requirements.txt`.
3. The web page is written in Python with NiceGUI (`app/ui.py`). Its scripts and styles come inside the pip package, so phones need no internet.

<a id="step-2"></a>
## 🧠 Step 2. Train the model

1. Download the **Messages** tab of the data collection sheet as CSV and save it as `data/messages.csv`.
2. Run:
   ```
   python train/train.py data/messages.csv
   ```
   This writes `models/model.joblib` and, in `results/`: `results.json`, `misclassified.csv`, `train_split.csv`, `test_split.csv`.
3. **Future work, not used in the paper:** optional transformer comparison. To try it, open `train/transformer_colab.ipynb` in Google Colab (T4 GPU), upload the two split files, run all cells, and save the printed JSON as `results/transformer_results.json`.

<a id="step-3"></a>
## ⚙️ Step 3. Configure

1. Find the laptop's Wi-Fi IP address: Windows `ipconfig` (IPv4 Address), macOS/Linux `ip addr` or `ifconfig`. Example: `192.168.1.10`.
2. Create the HTTPS certificate for that IP (uses Docker, so no OpenSSL install is needed):
   ```
   docker run --rm -v "%cd%/deploy/certs:/certs" alpine/openssl req -x509 -nodes -newkey rsa:2048 -days 365 -keyout /certs/bantaymensahe.key -out /certs/bantaymensahe.crt -subj "/CN=BantayMensahe" -addext "subjectAltName=IP:192.168.1.10,DNS:localhost"
   ```
   (This is for Windows Command Prompt. In PowerShell use `"${PWD}/deploy/certs:/certs"`. On macOS/Linux use `"$(pwd)/deploy/certs:/certs"`, or run `sh deploy/make-cert.sh 192.168.1.10`.)
3. Copy `deploy/.env.example` to `deploy/.env` and set your own `DB_PASSWORD` and `ADMIN_PASSWORD`.

> ⚠️ `deploy/.env` and `deploy/certs/bantaymensahe.key` are secrets. Do not commit them or send them to anyone.

<a id="step-4"></a>
## 🚀 Step 4. Start

```
cd deploy
docker compose up -d --build
docker compose ps
```
All three services (`db`, `app`, `nginx`) should show `running` (db: `healthy`).

<a id="step-5"></a>
## 🔥 Step 5. Open the firewall to the local network only

- Windows: set the Wi-Fi network profile to **Private**, then in PowerShell as Administrator run `deploy\firewall-windows.ps1`.
- Linux: `sh deploy/firewall-linux.sh 192.168.1.0/24`.

Ports 8000 (app) and 5432 (database) are not published, so only Nginx is reachable.

<a id="step-6"></a>
## 🧪 Step 6. Test

| Test | Command or action | Saved output |
|---|---|---|
| Unit and API tests | `python -m pytest -q tests` | screenshot of the pass count |
| Phone access | On a phone on the same Wi-Fi, open `https://192.168.1.10`, accept the certificate warning, check a message | screenshot |
| HTTP redirect | open `http://192.168.1.10` and confirm it switches to `https://` | screenshot |
| Response time and load | `python tests/load_test.py https://192.168.1.10 --insecure` | `results/load_test.json` |
| Admin | `https://192.168.1.10/api/admin/stats` with the admin user and password | screenshot |
| Usability | 10 or more community members try the system and answer the SUS form | SUS Responses tab |

After retraining, copy the new `models/model.joblib` and call `POST /api/admin/reload-model` (or `docker compose restart app`).

<a id="stop"></a>
## 🛑 Stop

```
cd deploy
docker compose down        # keeps the database
docker compose down -v     # also deletes the database
```

> ⚠️ `down -v` permanently deletes all saved submissions.

<a id="git-safety"></a>
## 🔒 Git: what not to commit

`.gitignore` already excludes these:

| Pattern | Why |
|---|---|
| `.env`, `deploy/.env` | Passwords |
| `*.key`, `*.pem`, `deploy/certs/*` | HTTPS private key and certificates |
| `data/` | Original, unmasked messages |
| `*.db` | Local databases |
| `.venv/` | Installed packages, thousands of files; rebuild from `requirements.txt` |
| `__pycache__/` | Python cache |

First commit:

```
git add .
git status
git commit -m "Initial commit"
```

✅ Before committing, read the `git status` list. None of the files above should be in it. `deploy/.env.example` should be, with placeholder values only.

If one was already added, untrack it. The file stays on your laptop:

```
git rm -r --cached .venv
git rm --cached deploy/.env
```

> ⚠️ If a password or key was already pushed, untracking is not enough. Change the password or make a new certificate, because the old one stays in the Git history.

<a id="troubleshooting"></a>
## 🩺 Troubleshooting

| Problem | What to do |
|---|---|
| `LF will be replaced by CRLF` | Harmless line-ending notice on Windows. If the paths start with `.venv/`, check that `.venv/` is in `.gitignore`, then run `git rm -r --cached .venv` |
| PowerShell blocks `Activate.ps1` | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then activate again |
| `set DB_PASSWORD in .env` or `set ADMIN_PASSWORD in .env` | Create `deploy/.env` (Step 3) and run `docker compose` from `deploy/` |
| A service is not `running` | In `deploy/`, run `docker compose logs app` (or `db`, `nginx`) |
| Phone cannot open the page | Check that both are on the same Wi-Fi, the IP is still the same, and Step 5 is done. If the IP changed, make a new certificate |

<a id="privacy"></a>
## 🕵️ Privacy

The app stores only masked text (names, phone numbers, emails, codes, account numbers, and link paths are removed).
The raw `data/messages.csv` and the collection sheet hold original messages: keep them private and delete them after the study.

<a id="data-credit"></a>
## 📚 Data credit

Data: Chua, S. L. (2026). *PH spam and marketing SMS*. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). https://github.com/scottleechua/data

Changes made: personal details were masked, and the messages were split into training and test sets. The message CSVs in `results/` include text from this dataset.
