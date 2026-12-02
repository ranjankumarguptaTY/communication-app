type ClassValue = string | false | null | undefined;

/** Join conditional class names. Keeps JSX readable without a dependency. */
export function cn(...values: ClassValue[]): string {
  return values.filter(Boolean).join(' ');
}
