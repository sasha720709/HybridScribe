export interface Article {
  id: string;
  url: string;
  title: string;
  published_at: string;
  text_full: string;
  text_length: number;
  keywords: string[];
  annotation: string;
}

export interface ArticlesResponse {
  metadata: {
    timestamp: string;
    total_articles: number;
    source: string;
  };
  articles: Article[];
}
