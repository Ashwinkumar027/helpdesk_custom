# Helpdesk Custom (`helpdesk_custom`)

Custom Frappe app for Aionion Capital Helpdesk customizations (strictly scoped to **Clientcare** without modifying core `frappe` or `helpdesk`).

## Features
1. **Clientcare Sender Display Name (`Email Queue` override):**
   - Forces `sender` and the raw RFC-822 MIME `From:` header to `Clientcare Aionion <clientcare@aionioncapital.com>` on all outgoing emails from `clientcare@aionioncapital.com` (Replies, Forwards, Acknowledgments).
2. **Clientcare Reply Attribution (`Communication` hook):**
   - Adds Gmail-style `On <Date> at <Time> <Sender Name> <email> wrote:` attribution above quoted `<blockquote>` replies on Clientcare tickets.
