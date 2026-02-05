export interface SearchResultItem {
  uuid_: string;
  title: string;
  annotation: string;
  link: string;
  score: number;
  best_chunk_id: number;
}

export interface SearchResponse {
  results: SearchResultItem[];
}

export interface ArticleContentResponse {
  uuid_: string;
  content: string; 
}

export interface SearchQuery {
    query: string;
}