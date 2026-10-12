import Image from "next/image";

type Mockup = { id?: string; view: string; colour: string; image_url: string; variant_id?: string | null };

export function MockupEditor({ mockups }: { mockups: Mockup[] }) {
  return <section className="admin-form-section"><h2>Product mockups</h2><p>Upload front, back and side views for each colour or variant.</p><div className="admin-media-grid">{mockups.map(mockup => <article key={mockup.id ?? `${mockup.view}-${mockup.colour}`}><Image src={mockup.image_url} alt={`${mockup.colour} ${mockup.view} mockup`} width={180} height={180}/><strong>{mockup.view}</strong><small>{mockup.colour}</small></article>)}</div><button className="btn btn-secondary" type="button">Add mockup view</button></section>;
}
