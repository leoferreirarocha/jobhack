"""Email channel. Reuses the existing SMTP delivery and its reservation."""

import re
import smtplib
import ssl

from .. import delivery, languages
from ..matching import fold

KINDS = {
    "applications": r"^(?:vagas?|jobs?|careers?|carreiras?|recrut\w*|recruit\w*|talent\w*|curriculos?|cv|resumes?|hiring|selecao|rh|hr|people|gente|trabalhe\w*|apply|candidat\w*|empregos?)\b",
    "administrative": r"^(?:privacy|privacidade|dpo|legal|juridico|financeiro|finance|billing|nfe?|cobranca|compliance|admin\w*|security|abuse|noreply|no.reply|postmaster|lgpd)\b",
    "commercial": r"^(?:sales|vendas|comercial|business|partners?|parcerias?|marketing|press|imprensa|media)\b",
    "questions": r"^(?:support|suporte|help|ajuda|faq|sac|atendimento|duvidas|accessib\w*|accommodat\w*)\b",
}


def classify(address, context=""):
    """applications, questions, administrative, commercial, generic or person."""
    local = re.sub(r"[._-]+", " ", fold(address.split("@")[0]))
    for kind, rule in KINDS.items():
        if re.search(rule, local):
            return kind
    if re.match(r"(?:contato|contact|info|hello|ola|oi|geral|team|office|mail|email)\b", local):
        return "generic"
    return "person"


def destination(job, plan):
    """(address, kind, reason). Only addresses the posting names for resumes, in the
    domains the candidate authorized."""
    address = delivery.recipient(job)
    if not address:
        return "", "", "no-address"
    kind = classify(address)
    if kind in ("administrative", "commercial", "questions"):
        return address, kind, "address-purpose"
    from ..matching import terms

    if address.split("@")[1] not in {v.lower() for v in terms(plan.get("domains", ""))}:
        return address, kind, "domain-not-authorized"
    return address, kind, ""


def test(plan, secret):
    """Sign in and close. No message is sent."""
    if not secret or not plan.get("sender"):
        raise ValueError("Save the email account first.")
    try:
        with smtplib.SMTP_SSL(plan["host"], 465, timeout=20, context=ssl.create_default_context()) as smtp:
            smtp.login(plan["sender"], delivery.protect(secret, True))
            code, _ = smtp.noop()
        return dict(ok=code == 250, result="connected" if code == 250 else "refused")
    except smtplib.SMTPAuthenticationError:
        return dict(ok=False, result="password")
    except (smtplib.SMTPException, OSError):
        return dict(ok=False, result="connection")


def send(job, plan, approved, secret, document, reserve):
    """"accepted" only when the server took the message. Delivery to the inbox is
    unknown, and is never reported as confirmed."""
    active = languages.approved(job, plan, approved or {})[0]
    reserved = False

    def hold():
        nonlocal reserved
        reserve()
        reserved = True

    try:
        delivery.deliver(job, active, secret, document["pdf"], hold)
        return "accepted"
    except smtplib.SMTPRecipientsRefused:
        return "refused"
    except smtplib.SMTPAuthenticationError:
        return "password"
    except Exception:
        return "uncertain" if reserved else "connection"
