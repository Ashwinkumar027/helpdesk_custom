from frappe.email.doctype.email_queue.email_queue import EmailQueue

CLIENTCARE_EMAIL = "clientcare@aionioncapital.com"
CLIENTCARE_FROM = "Clientcare Aionion <clientcare@aionioncapital.com>"


class HelpdeskCustomEmailQueue(EmailQueue):
    def db_insert(self, *args, **kwargs):
        self._force_clientcare_sender()
        return super().db_insert(*args, **kwargs)

    def _force_clientcare_sender(self):
        if not self.sender or CLIENTCARE_EMAIL not in self.sender.lower():
            return

        self.sender = CLIENTCARE_FROM
        if not self.message:
            return

        sep = "\r\n\r\n" if "\r\n\r\n" in self.message else ("\n\n" if "\n\n" in self.message else "")
        if not sep:
            return

        hdr_block, body_block = self.message.split(sep, 1)
        line_sep = "\r\n" if "\r\n" in hdr_block else "\n"
        new_lines = []
        for line in hdr_block.split(line_sep):
            if line.lower().startswith("from:"):
                new_lines.append(f"From: {CLIENTCARE_FROM}")
            else:
                new_lines.append(line)

        self.message = line_sep.join(new_lines) + sep + body_block
