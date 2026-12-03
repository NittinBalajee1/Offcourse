import { useCallback, useState } from 'react';
import { readStored } from '../lib/storage';

export function usePersistentState<T>(
  key: string,
  initial: T,
  validate: (value: unknown) => value is T,
) {
  const [loaded] = useState(() => {
    try {
      return readStored(localStorage, key, initial, validate);
    } catch {
      return {
        value: initial,
        error: 'Browser storage is unavailable. Changes last only in this tab.',
      };
    }
  });
  const [value, setValue] = useState<T>(loaded.value);
  const [error, setError] = useState<string | null>(loaded.error);
  const update = useCallback(
    (next: T | ((previous: T) => T)) => {
      const updated = typeof next === 'function' ? (next as (previous: T) => T)(value) : next;
      try {
        localStorage.setItem(key, JSON.stringify({ version: 1, value: updated }));
        setError(null);
      } catch {
        setError('Could not save to browser storage. Changes are held in this tab only.');
      }
      setValue(updated);
    },
    [key, value],
  );
  return { value, update, error };
}
