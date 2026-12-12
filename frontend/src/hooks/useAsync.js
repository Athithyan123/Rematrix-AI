import { useCallback, useState } from 'react';

/**
 * Lightweight hook for async API actions with consistent loading and error handling.
 */
export function useAsync(asyncFn) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const execute = useCallback(
    async (...args) => {
      setIsLoading(true);
      setError(null);
      try {
        const result = await asyncFn(...args);
        setData(result);
        return result;
      } catch (err) {
        const message = err?.message || 'Operation failed';
        setError(message);
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    [asyncFn]
  );

  return { data, error, isLoading, execute, setData };
}
