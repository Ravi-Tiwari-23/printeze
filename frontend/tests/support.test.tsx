import assert from "node:assert/strict";
import {describe,it} from "node:test";
import {renderToStaticMarkup} from "react-dom/server";
import {SupportWorkspace} from "../components/support/workspace";
import {SupportLauncher} from "../components/support/launcher";
import {HelpCenter} from "../components/support/help-center";

describe("support interfaces",()=>{
  it("starts with searchable FAQs and keeps customer requests private",()=>{
    const html=renderToStaticMarkup(<HelpCenter/>);
    for(const label of ["Orders &amp; Delivery","Customization &amp; Design","Payments","Refunds &amp; Replacement","Bulk Orders","Account &amp; Login","Product &amp; Printing Quality"]) assert.match(html,new RegExp(label));
    assert.match(html,/<details/);
    assert.match(html,/My order is delayed/);
    assert.doesNotMatch(html,/Checking availability|Customer sign-in|Failed to fetch/);
    assert.doesNotMatch(html,/Subject<input/);
    const dashboard=renderToStaticMarkup(<SupportWorkspace/>);
    assert.match(dashboard,/My Support Requests/);
    assert.doesNotMatch(dashboard,/Checking availability|Customer sign-in|Notifications/);
    const launcher=renderToStaticMarkup(<SupportLauncher/>);
    assert.match(launcher,/aria-expanded="false"/);
    assert.match(launcher,/Help &amp; Support/);
  });
  it("provides queue, tickets, saved replies and private staff controls",()=>{
    const html=renderToStaticMarkup(<SupportWorkspace staff/>);
    for(const label of ["Unassigned","My Chats","Waiting","Resolved","Tickets","Saved Replies","Agent Profile"]) assert.ok(html.includes(label));
    assert.match(html,/Staff sign-in/);
  });
});
