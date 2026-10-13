import assert from "node:assert/strict";
import {describe,it} from "node:test";
import {renderToStaticMarkup} from "react-dom/server";
import {SupportWorkspace} from "../components/support/workspace";
import {SupportLauncher} from "../components/support/launcher";

describe("support interfaces",()=>{
  it("offers accessible customer help without promising an online agent",()=>{
    const html=renderToStaticMarkup(<SupportWorkspace/>);
    assert.match(html,/Help &amp; Support/);assert.match(html,/Checking availability/);
    assert.match(html,/Subject/);assert.doesNotMatch(html,/Internal note/);
    assert.match(renderToStaticMarkup(<SupportLauncher/>),/href="\/support\/chat"/);
  });
  it("provides queue, tickets, saved replies and private staff controls",()=>{
    const html=renderToStaticMarkup(<SupportWorkspace staff/>);
    for(const label of ["Unassigned","My Chats","Waiting","Resolved","Tickets","Saved Replies","Agent Profile"]) assert.ok(html.includes(label));
    assert.match(html,/Staff sign-in/);
  });
});
