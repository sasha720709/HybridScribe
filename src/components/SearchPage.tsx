import { useState } from 'react';
import { Search } from 'lucide-react';
import type { Article } from '../types/article';
import ArticleCard from './ArticleCard';

interface SearchPageProps {
  onArticleClick: (articleId: string, articles: Article[]) => void;
}

export default function SearchPage({ onArticleClick }: SearchPageProps) {
  const [query, setQuery] = useState('');
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!query.trim()) return;

    setLoading(true);
    setError(null);
    setHasSearched(true);

    try {
      const response = await fetch('/api/search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query: query.trim() }),
      });

      if (!response.ok) {
        throw new Error('Search failed');
      }

      const data = await response.json();
      setArticles(data.articles || []);
    } catch (err) {
      setError('Failed to search articles. Please try again.');
      console.error('Search error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="max-w-6xl mx-auto px-4 py-12">
        <header className="mb-12">
          <h1 className="text-5xl font-bold text-slate-900 mb-4 tracking-tight">
            News Archive
          </h1>
          <p className="text-lg text-slate-600">
            Search through our collection of articles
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

        {!loading && hasSearched && articles.length === 0 && (
          <div className="text-center py-20">
            <p className="text-xl text-slate-600">No articles found for "{query}"</p>
          </div>
        )}

        {!loading && articles.length > 0 && (
          <div className="space-y-6">
            <p className="text-sm text-slate-600 mb-4">
              Found {articles.length} article{articles.length !== 1 ? 's' : ''}
            </p>
            {articles.map((article) => (
              <ArticleCard
                key={article.id}
                article={article}
                onClick={() => onArticleClick(article.id, articles)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
