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
            "<!doctype html><html><body style='font-family:Arial,sans-serif;color:#173b2d'>"
            "<div style='max-width:600px;margin:auto'><h1 style='color:#176b4d'>Printeze Shop</h1>"
            f"{body_html}<p>Team Printeze<br>printeze.shop</p></div></body></html>"
        ),
        text=f"Printeze Shop\n\n{body_text}\n\nTeam Printeze\nprinteze.shop",
    )


def render_email(template: str, payload: dict) -> RenderedEmail:
    name = escape(str(payload.get("name", "Customer")))
    if template in {"customer_verify", "seller_verify"}:
        url = escape(str(payload["verification_url"]), quote=True)
        audience = "seller" if template == "seller_verify" else "customer"
        return _wrap(
            "Verify your Printeze Shop email",
            f"<p>Dear {name},</p><p>Verify your {audience} email address to continue.</p><p><a href='{url}'>Verify email address</a></p>",
            f"Dear {name},\n\nVerify your {audience} email address:\n{payload['verification_url']}",
        )
    if template == "customer_welcome":
        return _wrap(
            "Welcome to Printeze Shop!",
            f"<p>Dear {name},</p><p>Thank you for creating your account with Printeze Shop.</p><p>We're excited to help you turn your ideas into personalized products. Explore T-shirts, mugs, gifts, printing services and more. Customize your favorite products and see how they look before ordering.</p><p>Happy customizing!</p>",
            f"Dear {name},\n\nThank you for creating your account with Printeze Shop.\n\nWe're excited to help you turn your ideas into personalized products. Explore T-shirts, mugs, gifts, printing services and more. Customize your favorite products and see how they look before ordering.\n\nHappy customizing!",
        )
    if template == "seller_acknowledgement":
        shop = escape(str(payload["shop_name"]))
        return _wrap(
            "Printeze seller registration received",
            f"<p>Dear {name},</p><p>We received the registration for {shop}. Printeze will review it before publishing is enabled.</p>",
            f"Dear {name},\n\nWe received the registration for {payload['shop_name']}. Printeze will review it before publishing is enabled.",
        )
    if template == "password_reset":
        url = escape(str(payload["reset_url"]), quote=True)
        return _wrap(
            "Reset your Printeze Shop password",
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
