import { useCallback, useEffect, useRef, useState } from "react";

export type AsyncState<T> =
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error" };

/**
 * Загрузка данных с состояниями loading/success/error и повторным запуском.
 * `key` описывает зависимости загрузки: его изменение перезапускает запрос.
 */
export function useAsync<T>(loader: () => Promise<T>, key: string) {
  const [state, setState] = useState<AsyncState<T>>({ status: "loading" });
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  const run = useCallback(() => {
    let active = true;
    setState({ status: "loading" });
    loaderRef
      .current()
      .then((data) => {
        if (active) {
          setState({ status: "success", data });
        }
      })
      .catch(() => {
        if (active) {
          setState({ status: "error" });
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => run(), [run, key]);

  return { state, reload: run };
}
