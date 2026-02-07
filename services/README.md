# CMM Automation System  
### PDF → WhatsApp Auto Sender (Raspberry Pi + WhatsApp Cloud API)

This project automates sending CMM-generated PDF reports to predefined WhatsApp numbers.  
The operator only needs to drop the PDF in a shared folder. The Raspberry Pi (or laptop in demo mode) detects the file, adds a timestamp, and sends it through WhatsApp Cloud API.

---

## 📌 Project Workflow (Simple)
1. Operator copies PDF into `data/incoming/`.
2. App detects new file.
3. App waits until file copy is completed.
4. Timestamp (“Received At”) is captured.
5. App sends PDF to all WhatsApp numbers using Cloud API.
6. If sending succeeds → file is deleted.
7. If sending fails → moved to `data/failed/` and retried later.
8. Operator can update WhatsApp numbers through the Web UI:
   - Connect phone to Pi hotspot
   - Open browser
   - Go to: `http://<pi-ip>:5000`

---

## 📁 Folder Structure
