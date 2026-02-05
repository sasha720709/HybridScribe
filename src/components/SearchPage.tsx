import { useState, useEffect } from "react"; // Добавил useEffect для синхронизации, если нужно
import { Search } from "lucide-react";
import { searchArticles } from "../api/apirequests";
import type { SearchResultItem } from "../types/api";
import ArticleCard from "./ArticleCard";

interface SearchPageProps {
  onArticleClick: (articleId: string, articles: SearchResultItem[]) => void;
  initialQuery: string;
  initialResults: SearchResultItem[];
  initialHasSearched: boolean;
  onSearchSuccess: (query: string, results: SearchResultItem[]) => void;
}

export default function SearchPage({
  onArticleClick,
  initialQuery,
  initialResults,
  initialHasSearched,
  onSearchSuccess,
}: SearchPageProps) {
  // Инициализируем стейт значениями из пропсов (родителя)
  const [query, setQuery] = useState(initialQuery);
  const [articles, setArticles] = useState<SearchResultItem[]>(initialResults);
  const [hasSearched, setHasSearched] = useState(initialHasSearched);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!query.trim()) return;

    setLoading(true);
    setError(null);
    setHasSearched(true);

    try {
      const data = await searchArticles(query.trim());

      const newResults = data.results || [];
      setArticles(newResults);

      onSearchSuccess(query.trim(), newResults);
    } catch (err: any) {
      setError(err.message || "Failed to search articles.");
      console.error("Search error:", err);
      setArticles([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="max-w-6xl mx-auto px-4 py-12">
        <header className="mb-12">
          <h1 className="text-5xl font-bold text-slate-900 mb-4 tracking-tight">
            HybridScribe
          </h1>
          <p className="text-lg text-slate-600">
            Search through the collection of articles
          </p>
        </header>

        <form onSubmit={handleSearch} className="mb-12">
          <div className="relative">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search for articles..."
              className="w-full px-6 py-4 pr-14 text-lg rounded-2xl border-2 border-slate-200 focus:border-blue-500 focus:outline-none focus:ring-4 focus:ring-blue-100 transition-all shadow-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="absolute right-3 top-1/2 -translate-y-1/2 p-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors disabled:bg-blue-300 disabled:cursor-not-allowed"
            >
              <Search className="w-5 h-5" />
            </button>
          </div>
        </form>

        {loading && (
          <div className="flex justify-center items-center py-20">
            <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent"></div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border-2 border-red-200 text-red-800 px-6 py-4 rounded-xl mb-8">
            {error}
          </div>
        )}

        {/* Логика отображения: Если не грузимся, и уже искали, и результатов 0 */}
        {!loading && hasSearched && articles.length === 0 && (
          <div className="text-center py-20">
            <p className="text-xl text-slate-600">
              No articles found for "{query}"
            </p>
          </div>
        )}

        {!loading && articles.length > 0 && (
          <div className="space-y-6">
            <p className="text-sm text-slate-600 mb-4">
              Found {articles.length} article{articles.length !== 1 ? "s" : ""}
            </p>
            {articles.map((article) => (
              <ArticleCard
                key={article.uuid_}
                article={article}
                onClick={() => onArticleClick(article.uuid_, articles)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
