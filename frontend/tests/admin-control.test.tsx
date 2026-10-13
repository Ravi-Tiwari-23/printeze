import assert from "node:assert/strict";
import {describe,it} from "node:test";
import {renderToStaticMarkup} from "react-dom/server";
import {AdminControlCenter} from "../components/admin/control-center";
import {StaffLogin} from "../components/admin/staff-login";

describe("admin control center",()=>{
  it("requires an authenticator code and offers no public registration",()=>{
    const html=renderToStaticMarkup(<StaffLogin/>);
    assert.match(html,/Authenticator code/);assert.match(html,/one-time-code/);assert.doesNotMatch(html,/register|Admin key/i);
  });
  it("shows only sections allowed for the signed-in role",()=>{
    const html=renderToStaticMarkup(<AdminControlCenter initialStaff={{id:"staff",email:"catalogue@example.com",role:"CATALOGUE_MANAGER",permissions:["overview","catalogue"],status:"ACTIVE"}}/>);
    assert.match(html,/Products/);assert.match(html,/Categories/);assert.doesNotMatch(html,/>Payments<|>Staff<|>Customers<|>Orders</);
  });
});
