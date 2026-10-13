from dataclasses import dataclass
from html import escape

from app.notifications.order_templates import ORDER_TEMPLATES


@dataclass(frozen=True)
class RenderedEmail:
    subject: str
    html: str
    text: str


def _wrap(title: str, body_html: str, body_text: str) -> RenderedEmail:
    return RenderedEmail(
        subject=title,
        html=(
            "<!doctype html><html><body style='font-family:Arial,sans-serif;color:#102C4B'>"
            "<div style='max-width:600px;margin:auto'><h1 style='color:#102C4B'>Printezy<span style='color:#E64E45'>.shop</span></h1>"
            f"{body_html}<p>Team Printezy.shop<br>printezy.shop</p></div></body></html>"
        ),
        text=f"Printezy.shop\n\n{body_text}\n\nTeam Printezy.shop\nprintezy.shop",
    )


def render_email(template: str, payload: dict) -> RenderedEmail:
    if template in {"support_acknowledgement", "support_reply", "support_resolved", "support_escalated"}:
        titles = {"support_acknowledgement":"Support request received", "support_reply":"New support reply", "support_resolved":"Support request resolved", "support_escalated":"Support request escalated"}
        reference = escape(str(payload["reference"]))
        url = escape(str(payload["action_url"]), quote=True)
        return _wrap(titles[template], f"<p>{titles[template]}: {reference}</p><p><a href='{url}'>Open secure support history</a></p>", f"{titles[template]}: {payload['reference']}\nOpen secure support history: {payload['action_url']}")
    name = escape(str(payload.get("name", "Customer")))
    if template in {"seller_approved", "seller_rejected", "admin_seller_application"}:
        title = {"seller_approved":"Seller application approved", "seller_rejected":"Seller application rejected", "admin_seller_application":"New seller application"}[template]
        reason = escape(str(payload.get("reason", "View the secure dashboard for details.")))
        url = escape(str(payload["action_url"]), quote=True)
        return _wrap(title, f"<p>Dear {name},</p><p>{reason}</p><p><a href='{url}'>Open dashboard</a></p>", f"{title}\n{payload.get('reason', '')}\n{payload['action_url']}")
    if template == "staff_invitation":
        url = escape(str(payload["action_url"]), quote=True)
        role = escape(str(payload["role"]).replace("_", " "))
        return _wrap("Your Printezy.shop staff invitation", f"<p>You have been invited as {role}.</p><p>This link expires in 48 hours. Set your password and authenticator to activate your account.</p><p><a href='{url}'>Accept invitation</a></p>", f"You have been invited as {role}. This link expires in 48 hours. Set your password and authenticator: {payload['action_url']}")
    if template in {"customer_verify", "seller_verify"}:
        url = escape(str(payload["verification_url"]), quote=True)
        audience = "seller" if template == "seller_verify" else "customer"
        return _wrap(
            "Verify your Printezy.shop email",
            f"<p>Dear {name},</p><p>Verify your {audience} email address to continue.</p><p><a href='{url}'>Verify email address</a></p>",
            f"Dear {name},\n\nVerify your {audience} email address:\n{payload['verification_url']}",
        )
    if template == "customer_welcome":
        return _wrap(
            "Welcome to Printezy.shop!",
            f"<p>Dear {name},</p><p>Thank you for creating your account with Printezy.shop.</p><p>We're excited to help you turn your ideas into personalised products. Explore T-shirts, mugs, gifts, printing services and more. Customise your favourite products and see how they look before ordering.</p><p>Happy customising!</p>",
            f"Dear {name},\n\nThank you for creating your account with Printezy.shop.\n\nWe're excited to help you turn your ideas into personalised products. Explore T-shirts, mugs, gifts, printing services and more. Customise your favourite products and see how they look before ordering.\n\nHappy customising!",
        )
    if template == "seller_acknowledgement":
        shop = escape(str(payload["shop_name"]))
        return _wrap(
            "Printezy.shop seller registration received",
            f"<p>Dear {name},</p><p>We received the registration for {shop}. Printezy.shop will review it before publishing is enabled.</p>",
            f"Dear {name},\n\nWe received the registration for {payload['shop_name']}. Printezy.shop will review it before publishing is enabled.",
        )
    if template == "password_reset":
        url = escape(str(payload["reset_url"]), quote=True)
        return _wrap(
            "Reset your Printezy.shop password",
            f"<p>Dear {name},</p><p>Use this time-limited link to reset your password.</p><p><a href='{url}'>Reset password</a></p>",
            f"Dear {name},\n\nReset your password using this time-limited link:\n{payload['reset_url']}",
        )
    if template in ORDER_TEMPLATES:
        definition = ORDER_TEMPLATES[template]
        action_url = escape(str(payload.get("action_url", "")), quote=True)
        fields = {key: escape(str(payload.get(key, ""))) for key in (
            "order_id", "product", "quantity", "variant", "customization", "total", "delivery"
        )}
        details = "<p>" + "<br>".join(
            f"<strong>{label}:</strong> {fields[key]}" for key, label in (
                ("order_id", "Order ID"), ("product", "Product"), ("quantity", "Quantity"),
                ("variant", "Variant"), ("customization", "Customization"),
                ("total", "Total"), ("delivery", "Delivery"),
            )
        ) + "</p>"
        button = f"<p><a href='{action_url}'>View secure order details</a></p>" if action_url else ""
        text_details = "\n".join(
            f"{label}: {payload.get(key, '')}" for key, label in (
                ("order_id", "Order ID"), ("product", "Product"), ("quantity", "Quantity"),
                ("variant", "Variant"), ("customization", "Customization"),
                ("total", "Total"), ("delivery", "Delivery"),
            )
        )
        return _wrap(
            definition.subject,
            f"<p>Dear {name},</p><h2>{escape(definition.heading)}</h2>"
            f"<p>{escape(definition.message)}</p>{details}{button}",
            f"Dear {name},\n\n{definition.heading}\n{definition.message}\n\n{text_details}"
            f"\n\nView secure order details: {payload.get('action_url', '')}",
        )
    raise ValueError(f"Unknown email template: {template}")
