import { useEffect, useState } from 'react';

import { getHealth } from '../api/health';

export function BackendHealth() {
  const [message, setMessage] = useState('Checking backend…');

  useEffect(() => {
    const controller = new AbortController();
    void getHealth(controller.signal)
      .then(() => setMessage('Backend process: ok'))
      .catch(() => {
        if (!controller.signal.aborted) {
          setMessage('Backend unavailable. Start FastAPI on port 8000.');
        }
      });
    return () => controller.abort();
  }, []);

  return <p role="status">{message}</p>;
}
