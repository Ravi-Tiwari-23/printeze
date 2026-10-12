from dataclasses import dataclass


@dataclass(frozen=True)
class OrderTemplate:
    subject: str
    heading: str
    message: str


ORDER_TEMPLATES = {
    "customer_order_confirmation": OrderTemplate(
        "Your Printeze Order Is Confirmed", "Your order is confirmed",
        "Payment is confirmed and the responsible print partner has received the production job.",
    ),
    "seller_new_order": OrderTemplate(
        "New Print Order Received — Printeze Shop", "A new print job is ready",
        "A confirmed marketplace order has been assigned to your shop.",
    ),
    "admin_order_confirmation": OrderTemplate(
        "New Confirmed Marketplace Order — Printeze Shop", "Marketplace order confirmed",
        "A paid order created one or more seller-owned print jobs.",
    ),
    "design_approval_request": OrderTemplate(
        "Your design needs approval — Printeze Shop", "Please review your design",
        "Production is paused until you review the latest design status in your account.",
    ),
    "customer_order_shipped": OrderTemplate(
        "Your Printeze order has shipped", "Your order is on the way",
        "Your print partner marked this order as shipped.",
    ),
    "customer_order_delivered": OrderTemplate(
        "Your Printeze order was delivered", "Order delivered",
        "Your personalised order has been marked as delivered.",
    ),
    "customer_order_cancelled": OrderTemplate(
        "Your Printeze order was cancelled", "Order cancelled",
        "A print job in your order was cancelled. Printeze support can help with next steps.",
    ),
    "seller_escalation": OrderTemplate(
        "Print job needs attention — Printeze Shop", "Printeze escalated a print job",
        "Open the authenticated seller dashboard to review the operational note.",
    ),
    "admin_fulfilment_issue": OrderTemplate(
        "Fulfilment issue reported — Printeze Shop", "A seller reported a production issue",
        "Review the print job in the protected administration dashboard.",
    ),
}
