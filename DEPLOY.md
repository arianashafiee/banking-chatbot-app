# Deploy Banking Chatbot

## Option A — Streamlit Community Cloud (recommended)

1. Push this folder to a **public** GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app** and select:
   - **Repository:** your `banking_chatbot_app` repo
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **Python version:** `3.11` (**required** — default 3.13 will fail with "Error installing requirements")
4. Click **Deploy**. First boot downloads the Banking77 model (~1–2 min).

If you already deployed and see **Error installing requirements**:
1. Open **Manage app → Settings** and set **Python version** to **3.11**
2. Click **Reboot app** (or redeploy after pushing the latest `requirements.txt`)

No secrets are required; the app uses the public Hugging Face model `lxyuan/banking-intent-distilbert-classifier`.

## Option B — Render

1. Push to GitHub.
2. In [Render](https://render.com), create a **Blueprint** from this repo (uses `render.yaml`).
3. Free tier may be slow on cold start; upgrade if the ML model exceeds memory.

## Option C — Run locally (same as dev)

```bash
cd banking_chatbot_app
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Push to GitHub (one-time)

```bash
cd banking_chatbot_app
git add .
git commit -m "Banking77 chatbot ready for deployment"
git remote add origin https://github.com/YOUR_USERNAME/banking-chatbot-app.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username.
