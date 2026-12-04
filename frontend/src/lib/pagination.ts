/** Shape of every paginated list the API returns (`Page[T]` on the server). */
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface PageQuery {
  page?: number;
  size?: number;
  search?: string;
}

export const DEFAULT_PAGE_SIZE = 20;
/** The server caps `size` at this; option lists (groups in a picker) use it. */
export const MAX_PAGE_SIZE = 100;

/** Query params for a list call, dropping empty values. */
export function pageParams(query: PageQuery = {}): Record<string, string | number> {
  const params: Record<string, string | number> = {
    page: query.page ?? 1,
    size: query.size ?? DEFAULT_PAGE_SIZE,
  };
  const search = query.search?.trim();
  if (search) params.search = search;
  return params;
}
