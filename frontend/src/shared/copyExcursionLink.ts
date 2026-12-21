export interface ClipboardWriter {
  writeText(text: string): Promise<void>;
}

export async function copyExcursionLink(
  excursionId: number,
  origin: string,
  clipboard: ClipboardWriter | undefined,
): Promise<void> {
  throw new Error("Not implemented: share excursion");
}
