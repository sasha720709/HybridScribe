import type { SearchResponse, ArticleContentResponse, SearchQuery } from '../types/api';

const API_BASE_URL = 'http://localhost:8000';

/**
 * 1. Функция поиска (POST /search)
 */
export async function searchArticles(query: string): Promise<SearchResponse> {
  const url = `${API_BASE_URL}/search`;

  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ query } as SearchQuery),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `Search failed: ${response.statusText}`);
    }

    return await response.json();

  } catch (error) {
    console.error('API Error:', error);
    throw error;
  }
}

/**
 * 2. Функция получения контента (GET /article/{uuid})
 * Вызывается, когда пользователь кликает на статью в результатах
 */
export async function getArticleContent(uuid: string): Promise<ArticleContentResponse> {
  if (!uuid) throw new Error("UUID is required");

  const url = `${API_BASE_URL}/article/${uuid}`;

  try {
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      if (response.status === 404) {
         throw new Error("Article not found in vault");
      }
      throw new Error(`Fetch content failed: ${response.statusText}`);
    }

    return await response.json();

  } catch (error) {
    console.error('API Error:', error);
    throw error;
  }
}