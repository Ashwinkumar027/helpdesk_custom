import frappe

CLIENTCARE_EMAIL = "clientcare@aionioncapital.com"
CLIENTCARE_NAME = "Clientcare Aionion"


def add_clientcare_reply_attribution(doc, method=None):
    """Add Gmail-style 'On <date> <sender> wrote:' header above quoted replies on Clientcare tickets."""
    try:
        if (
            doc.reference_doctype != "HD Ticket"
            or not doc.reference_name
            or doc.sent_or_received != "Sent"
            or doc.communication_medium != "Email"
        ):
            return

        team = frappe.db.get_value("HD Ticket", doc.reference_name, "agent_group")
        if team != "Clientcare":
            return

        doc.sender_full_name = CLIENTCARE_NAME
        doc.sender = CLIENTCARE_EMAIL

        content = doc.content or ""
        marker = '<p class="reply-to-content"></p><blockquote>'
        has_unattributed_marker = marker in content
        has_plain_bq = "<blockquote>" in content and "gmail_attr" not in content

        if not (has_unattributed_marker or has_plain_bq) or "Forwarded message" in content:
            return

        prev_list = frappe.get_all(
            "Communication",
            filters={
                "reference_doctype": "HD Ticket",
                "reference_name": doc.reference_name,
                "communication_medium": "Email",
                "communication_type": "Communication",
            },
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
        styled_bq = '<blockquote style="margin:0 0 0 0.8ex;border-left:1px solid #ccc;padding-left:1ex;">'

        if has_unattributed_marker:
            doc.content = content.replace(marker, '<p class="reply-to-content"></p>' + attr_html + styled_bq, 1)
        elif "<blockquote>" in content:
            doc.content = content.replace("<blockquote>", attr_html + styled_bq, 1)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "helpdesk_custom: add_clientcare_reply_attribution failed")
