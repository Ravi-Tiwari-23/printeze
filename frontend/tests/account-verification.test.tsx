import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import { AccountTokenFlow } from "@/components/account/account-token-flow";

describe("account email and password token flows", () => {
  it("renders verification and resend guidance", () => {
    const html = renderToStaticMarkup(<AccountTokenFlow mode="verify" token="example-token" />);
    assert.match(html, /Verify your email/);
    assert.match(html, /Verify email address/);
    assert.match(html, /Resend verification email/);
  });

  it("renders forgot and reset password forms", () => {
    const forgot = renderToStaticMarkup(<AccountTokenFlow mode="forgot" />);
    const reset = renderToStaticMarkup(<AccountTokenFlow mode="reset" token="reset-token" />);
    assert.match(forgot, /Email address/);
    assert.match(forgot, /Send password reset email/);
    assert.match(reset, /New password/);
    assert.match(reset, /Confirm password/);
  });
});
