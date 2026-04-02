# IPv6 Readiness Analyzer

---

## 1. What This Tool Does

This tool helps you check if a domain is ready for IPv6.

It checks two DNS records:

* AAAA record (IPv6 support)
* MX record (mail server setup)

After analysis, you get:

* On-screen results in the web app
* CSV export
* PDF report

---

## 2. Folder Structure (Simple View)

* `backend` → Processing engine and API service
* `frontend` → Web interface for entering domains and viewing results

---

## 3. Prerequisites

Please install these before you start:

* Python 3.11 or newer
* Node.js 18 or newer
* Internet connection (required for DNS checks)

---

## 4. Getting the Project

Clone the repository from GitHub:

```bash
git clone https://github.com/enigma2210/ipv6-readiness-scanner.git
cd ipv6-readiness-scanner
```

---

## 5. Backend Setup

1. Open a terminal
2. Move to backend folder:

```bash
cd backend
```

3. Create a virtual environment:

```bash
python -m venv venv
```

4. Activate the virtual environment:

### Windows (PowerShell)

```bash
venv\Scripts\Activate.ps1
```

### Mac/Linux

```bash
source venv/bin/activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Start the backend server:

```bash
uvicorn api:app --reload
```

The backend will run at:

```
http://localhost:8000
```

---

## 6. Frontend Setup

1. Open a new terminal
2. Move to frontend folder:

```bash
cd frontend
```

3. Install dependencies:

```bash
npm install
```

4. Start the frontend:

```bash
npm run dev
```

The frontend will run at:

```
http://localhost:5173
```

---

## 7. How to Use the Tool

1. Open the frontend URL in your browser
2. Enter one domain or multiple domains (one per line)
3. Click **Analyze**
4. View results in the table
5. Download reports using:

   * **Download PDF**
   * **Export CSV**

---

## 8. Example Input

You can enter:

```
google.com
example.gov.in
```

You can also paste full URLs:

```
https://www.nia.nic.in/
```

The tool will automatically extract the domain.

---

## 9. Output Explanation

* **IPv6 Ready** → Domain has an AAAA record
* **Missing IPv6** → No AAAA record found
* **Mail Present** → MX record exists
* **No Mail** → No MX record found

---

## 10. Troubleshooting

### Problem: Backend is not running

**Symptoms:**

* Analyze button does not work
* API errors appear

**Fix:**

* Ensure backend terminal is running:

  ```bash
  uvicorn api:app --reload
  ```

---

### Problem: Port already in use

**Fix:**

```bash
uvicorn api:app --reload --port 8001
```

Then update frontend API URL:

### Windows:

```bash
set VITE_API_URL=http://localhost:8001
```

### Mac/Linux:

```bash
export VITE_API_URL=http://localhost:8001
```

---

### Problem: Frontend cannot connect to backend

**Fix:**

1. Open in browser:

```
http://localhost:8000/docs
```

2. If not working:

   * Restart backend
   * Restart frontend

---

## 11. Important Notes

* This tool checks DNS records only
* It does not perform latency or HTTP checks
* It works for any valid domain

---

## 12. Disclaimer

Results depend on live DNS configuration at the time of analysis.

This tool is intended for informational and assessment purposes only.
