app_name = "helpdesk_custom"
app_title = "Helpdesk Custom"
app_publisher = "Aionion Capital"
app_description = "Custom Helpdesk overrides for Clientcare sender display name and email reply attribution"
app_email = "clientcare@aionioncapital.com"
app_license = "mit"

# Override Email Queue to enforce Clientcare Aionion MIME From header synchronously on db_insert
override_doctype_class = {
    "Email Queue": "helpdesk_custom.overrides.email_queue.HelpdeskCustomEmailQueue"
}

# Add Gmail-style sender/date attribution above quoted replies on Clientcare tickets
doc_events = {
    "Communication": {
        "before_insert": "helpdesk_custom.overrides.communication.add_clientcare_reply_attribution"
    }
}
