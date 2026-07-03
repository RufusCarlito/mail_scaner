import win32com.client as win32
import pythoncom
import json
import os
from datetime import datetime

CONFIG_FILE = "config_relay_v3.json"

def zaladuj_ustawienia_v3():
    """Ładuje konfigurację z pliku JSON. W razie braku kluczy, uzupełnia domyślne."""
    domyslne = {
        "hours": [], 
        "days": [], 
        "whitelist": "", 
        "targets": "", 
        "keyword": "", 
        "custom_date": "",
        "custom_msg": "Przesyłam wiadomość.", 
        "interval": 5,
        "lang": "PL"
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                dane = json.load(f)
                for k, v in domyslne.items():
                    if k not in dane: 
                        dane[k] = v
                return dane
        except:
            return domyslne
    return domyslne

def zapisz_ustawienia_v3(dane):
    """Zapisuje bieżącą konfigurację z GUI do pliku JSON."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(dane, f, ensure_ascii=False, indent=4)

def get_smtp_address(msg):
    """Pobiera czysty adres e-mail nadawcy, obsługując konta Exchange (EX) oraz SMTP."""
    try:
        if msg.SenderEmailType == "EX":
            return msg.Sender.GetExchangeUser().PrimarySmtpAddress
        return msg.SenderEmailAddress
    except:
        return str(msg.SenderEmailAddress)

def sprawdz_poczte_diagnostyka(nadawcy_lista, keyword, lookback_dt):
    """Skanuje skrzynkę odbiorczą i filtruje maile od określonej daty Jet."""
    pythoncom.CoInitialize()
    znalezione = []
    nadawcy_clean = [n.strip().lower() for n in nadawcy_lista if n.strip()]

    try:
        outlook = win32.Dispatch("Outlook.Application").GetNamespace("MAPI")
        inbox = outlook.GetDefaultFolder(6)  # 6 = olFolderInbox
        messages = inbox.Items
        messages.Sort("[ReceivedTime]", True)

        # Pancerny format Jet (DD-MM-YYYY HH:MM) odporny na regionalne ustawienia systemu
        f_str = lookback_dt.strftime("%d-%m-%Y %H:%M")
        filter_str = f"[ReceivedTime] >= '{f_str}'"
        filtered_messages = messages.Restrict(filter_str)

        msg = filtered_messages.GetFirst()
        count = 0
        # Ograniczenie do 50 najnowszych wiadomości na iterację pętli
        while msg and count < 50:
            try:
                s_addr = get_smtp_address(msg).lower()
                subject = str(msg.Subject).lower()

                match_sender = any(n in s_addr for n in nadawcy_clean) if nadawcy_clean else True
                match_key = keyword.lower() in subject if keyword else True

                if match_sender and match_key:
                    # Anty-pętla zapobiegająca ponownemu przetwarzaniu wysłanych maili
                    if "id_procesu:" not in str(msg.Body).lower():
                        znalezione.append({
                            "entry_id": msg.EntryID, 
                            "subject": msg.Subject, 
                            "sender": s_addr
                        })
            except:
                pass
            msg = filtered_messages.GetNext()
            count += 1

        raport = f"{lookback_dt.strftime('%Y-%m-%d %H:%M')}. Found: {len(znalezione)}"
    except Exception as e:
        raport = f"ERR: {str(e)}"
    finally:
        pythoncom.CoUninitialize()
    return znalezione, raport

def wyslij_z_bufora(entry_id, odbiorcy_lista, custom_text):
    """Przesyła dalej wiadomość z bufora dodając stylową ramkę użytkownika na początku."""
    pythoncom.CoInitialize()
    try:
        outlook = win32.Dispatch("Outlook.Application").GetNamespace("MAPI")
        msg = outlook.GetItemFromID(entry_id)
        
        for cel in [o.strip() for o in odbiorcy_lista if o.strip()]:
            fwd = msg.Forward()
            fwd.To = cel
            fwd.HTMLBody = (
                f"<div style='font-family:Arial;border-left:4px solid #3498db;"
                f"padding:10px;background:#f8f9fa;margin-bottom:10px;'>"
                f"{custom_text}</div><br>" + fwd.HTMLBody
            )
            fwd.Send()
        return True
    except:
        return False
    finally:
        pythoncom.CoUninitialize()