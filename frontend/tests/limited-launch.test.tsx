import assert from "node:assert/strict";
import { it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import CheckoutPage from "../app/checkout/page";
import CustomerRegisterPage from "../app/account/customer/register/page";
import SellerRegisterPage from "../app/seller/register/page";
import ForgotPasswordPage from "../app/account/forgot-password/page";
import RegisterPage from "../app/account/register/page";

it("limited launch explains unavailable flows without offering forms", (t) => {
  const previous = process.env.NEXT_PUBLIC_LIMITED_LAUNCH;
  process.env.NEXT_PUBLIC_LIMITED_LAUNCH = "true";
  t.after(() => {
    if (previous === undefined) delete process.env.NEXT_PUBLIC_LIMITED_LAUNCH;
    else process.env.NEXT_PUBLIC_LIMITED_LAUNCH = previous;
  });
  for (const Page of [CheckoutPage, CustomerRegisterPage, RegisterPage, SellerRegisterPage, ForgotPasswordPage]) {
    const html = renderToStaticMarkup(<Page/>);
    assert.match(html, /temporarily unavailable/);
    assert.match(html, /href="\/shop"/);
    assert.doesNotMatch(html, /<form/);
  }
});
