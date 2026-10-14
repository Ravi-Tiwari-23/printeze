import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { directCartPayload } from "../lib/direct-purchase";
import { PurchasePanel } from "../components/marketplace/purchase-panel";
import type { Product } from "../lib/types";

const product: Product = { id:"p1",slug:"black-mug",name:"Black Mug",description:"Ceramic mug",starting_price:299,category_name:"Drinkware",customizable:true,bulk_available:true,featured:false,preview_kind:"mug",options:[],media:[],tags:[],collections:[],gift_options:{},quote_threshold:20,customization_config:{},price_tiers:[],variants:[{id:"v1",sku:"BLK",colour:"Black",size:"11 oz",material:"Ceramic",price_adjustment:0,stock_quantity:4,active:true}] };

describe("direct purchase without customization", () => {
  it("sends the selected variant and quantity with no design payload", () => {
    assert.deepEqual(directCartPayload(product,"v1",2),{product_id:"p1",variant_id:"v1",quantity:2,customization:{}});
  });
  it("rejects orders outside the product quantity rules before contacting the cart", () => {
    assert.throws(()=>directCartPayload({...product,minimum_quantity:5},"v1",2),/minimum order/);
    assert.throws(()=>directCartPayload(product,"v1",20),/quote/);
    assert.throws(()=>directCartPayload(product,"missing",1),/variant/);
  });
  it("renders both direct actions and retains optional customization and bulk enquiry", () => {
    const html=renderToStaticMarkup(<PurchasePanel product={product}/>);
    for(const label of ["Buy Now","Add to Cart","Customise this product","Request bulk quote"]){assert.ok(html.includes(label),`${label} is available`);}
  });
});
