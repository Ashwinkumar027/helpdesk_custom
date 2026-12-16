import email
import re
from email import encoders

import frappe
from frappe.email.doctype.email_queue.email_queue import EmailQueue

CLIENTCARE_EMAIL = "clientcare@aionioncapital.com"
CLIENTCARE_NAME = "Clientcare Aionion"
CLIENTCARE_FROM = f"{CLIENTCARE_NAME} <{CLIENTCARE_EMAIL}>"


class HelpdeskCustomEmailQueue(EmailQueue):
    def db_insert(self, *args, **kwargs):
        self._apply_clientcare_overrides()
        return super().db_insert(*args, **kwargs)

    def _apply_clientcare_overrides(self):
        if not self.sender or CLIENTCARE_EMAIL not in self.sender.lower():
            return

        self.sender = CLIENTCARE_FROM
        if not self.message:
            return

        try:
            mime = email.message_from_string(self.message)
            # 1. Force MIME From header to Clientcare Aionion
            if "From" in mime:
                mime.replace_header("From", CLIENTCARE_FROM)
            else:
                mime["From"] = CLIENTCARE_FROM

            # 2. Ensure To header is present when expose_recipients == "header" (never expose CC or BCC in To)
            if self.expose_recipients == "header":
                self._ensure_to_header(mime)

            # 3. Inject Gmail-style "On <date> <sender> wrote:" into HTML part for Clientcare ticket replies
            if self.reference_doctype == "HD Ticket" and self.reference_name:
                self._inject_reply_attribution(mime)

            self.message = mime.as_string()
        except Exception:
            # Fallback to safe header-only string rewrite
            sep = "\r\n\r\n" if "\r\n\r\n" in self.message else ("\n\n" if "\n\n" in self.message else "")
            if sep:
                hdr_block, body_block = self.message.split(sep, 1)
                line_sep = "\r\n" if "\r\n" in hdr_block else "\n"
                new_lines = [
                    f"From: {CLIENTCARE_FROM}" if line.lower().startswith("from:") else line
                    for line in hdr_block.split(line_sep)
                ]
                self.message = line_sep.join(new_lines) + sep + body_block

    def _ensure_to_header(self, mime):
        # If explicit X-Clientcare-To header was passed (e.g. from forward_hd_ticket), use it and remove helper header
        if "X-Clientcare-To" in mime:
            to_val = mime.get("X-Clientcare-To")
            del mime["X-Clientcare-To"]
            if to_val:
                if "To" in mime:
                    mime.replace_header("To", to_val)
                else:
                    mime["To"] = to_val
            return

        existing_to = (mime.get("To") or "").strip()
        if existing_to and existing_to != "<!--recipient-->":
            return

        cc_set = set()
        if self.show_as_cc:
            for c in self.show_as_cc.split(","):
                c_clean = c.strip().lower()
                if c_clean:
                    cc_set.add(c_clean)

        to_list = []
        for r in self.get("recipients") or []:
            rec = (r.get("recipient") or "").strip()
            if rec and rec.lower() not in cc_set and rec not in to_list:
                to_list.append(rec)

        if to_list:
            to_str = ", ".join(to_list)
            if "To" in mime:
                mime.replace_header("To", to_str)
            else:
                mime["To"] = to_str

    def _inject_reply_attribution(self, mime):
        team = frappe.db.get_value("HD Ticket", self.reference_name, "agent_group")
        if team != "Clientcare":
            return

        filters = {
            "reference_doctype": "HD Ticket",
            "reference_name": self.reference_name,
            "communication_medium": "Email",
            "communication_type": "Communication",
        }
        if self.communication:
            filters["name"] = ["!=", self.communication]

        prev_list = frappe.get_all(
            "Communication",
            filters=filters,
            fields=["sender", "sender_full_name", "creation"],
            order_by="creation desc",
            limit=1,
        )
        if not prev_list:
            return

        prev = prev_list[0]
        raw_sender = (prev.sender or "").strip()
        clean_email = raw_sender
        if "<" in raw_sender and ">" in raw_sender:
            clean_email = raw_sender.split("<", 1)[1].split(">", 1)[0].strip()

        if CLIENTCARE_EMAIL in clean_email.lower():
            disp_name = CLIENTCARE_NAME
            clean_email = CLIENTCARE_EMAIL
        elif clean_email.lower() in ("admin@example.com", "administrator"):
            tk = frappe.db.get_value(
                "HD Ticket", self.reference_name, ["raised_by", "custom_customer_name"], as_dict=True
            )
            clean_email = (tk.raised_by or clean_email) if tk else clean_email
            disp_name = (tk.custom_customer_name or "").strip() if tk else ""
            if not disp_name and "@" in clean_email:
                disp_name = clean_email.split("@", 1)[0].replace(".", " ").title()
        else:
            disp_name = (prev.sender_full_name or "").strip()
            if not disp_name and "<" in raw_sender:
                disp_name = raw_sender.split("<", 1)[0].strip().replace('"', "")
            if not disp_name and "@" in clean_email:
                disp_name = clean_email.split("@", 1)[0].replace(".", " ").title()

        date_str = frappe.utils.format_datetime(prev.creation, "EEE, MMM d, yyyy 'at' h:mm a")
        attr_html = (
            '<div class="gmail_attr" style="color:#5f6368;font-size:13px;margin:12px 0 6px 0;">'
            f"On {date_str} {disp_name} &lt;{clean_email}&gt; wrote:"
            "</div>"
        )
        marker_re = re.compile(
            r'(<p\b[^>]*class="reply-to-content"[^>]*>\s*</p>\s*)(<blockquote\b[^>]*>)',
            re.IGNORECASE,
        )
        bq_re = re.compile(r'(<blockquote\b[^>]*>)', re.IGNORECASE)

        for part in mime.walk():
            if part.get_content_type() != "text/html":
                continue
            payload = part.get_payload(decode=True)
            if not payload:
                continue
            charset = part.get_content_charset() or "utf-8"
            html = payload.decode(charset, errors="replace")

            if "Forwarded message" in html:
                continue

            new_html = None
            if marker_re.search(html):
                new_html = marker_re.sub(lambda m: m.group(1) + attr_html + m.group(2), html, count=1)
            elif "gmail_attr" not in html and bq_re.search(html):
                new_html = bq_re.sub(lambda m: attr_html + m.group(1), html, count=1)

            if new_html and new_html != html:
                if "Content-Transfer-Encoding" in part:
                    del part["Content-Transfer-Encoding"]
                part.set_payload(new_html.encode("utf-8"))
                part.set_charset("utf-8")
                encoders.encode_quopri(part)
