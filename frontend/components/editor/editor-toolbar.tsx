import type { DesignAction, DesignState } from "./design-state";
import { defaultTextLayer } from "./design-canvas";

type Props = { state: DesignState; dispatch: (action: DesignAction) => void; allowText: boolean; allowImage: boolean; onUpload?: (file: File) => void; printAreaId?: string };

export function EditorToolbar({ state, dispatch, allowText, allowImage, onUpload, printAreaId }: Props) {
  const selected = state.selectedLayerId;
  return <div className="editor-toolbar" aria-label="Design tools">{allowText && <button type="button" onClick={() => dispatch({ type: "add", layer: { ...defaultTextLayer(crypto.randomUUID()), printAreaId } })}>Add text</button>}{allowImage && <label className="editor-upload">Add image / logo<input type="file" accept="image/png,image/jpeg,image/webp" onChange={event => { const file = event.target.files?.[0]; if (file) onUpload?.(file); event.target.value = ""; }}/></label>}<button type="button" disabled={!selected} onClick={() => selected && dispatch({ type: "duplicate", id: selected, newId: crypto.randomUUID() })}>Duplicate</button><button type="button" disabled={!selected} onClick={() => selected && dispatch({ type: "reorder", id: selected, direction: "front" })}>Bring front</button><button type="button" disabled={!selected} onClick={() => selected && dispatch({ type: "delete", id: selected })}>Delete</button><button type="button" disabled={!state.history.length} onClick={() => dispatch({ type: "undo" })}>Undo</button><button type="button" disabled={!state.future.length} onClick={() => dispatch({ type: "redo" })}>Redo</button></div>;
}
