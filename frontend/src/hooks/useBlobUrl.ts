import { useEffect, useState } from "react";

interface BlobUrl {
  url: string | null;
  failed: boolean;
}

const EMPTY: BlobUrl = { url: null, failed: false };

// Protected pictures need the Authorization header, which <img src> cannot send, so they are fetched as blobs.
// The picture is loaded again when the key changes. A null key means that there is no picture.
export function useBlobUrl(
  key: string | null,
  load: (signal: AbortSignal) => Promise<Blob>,
): BlobUrl {
  const [state, setState] = useState(EMPTY);

  useEffect(() => {
    setState(EMPTY);
    if (key === null) return;
    const controller = new AbortController();
    let objectUrl: string | null = null;
    load(controller.signal).then(
      (blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setState({ url: objectUrl, failed: false });
      },
      () => {
        if (!controller.signal.aborted) setState({ url: null, failed: true });
      },
    );
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
    // `load` is a new function on every render; the key says when the picture really changes.
  }, [key]);

  return state;
}
