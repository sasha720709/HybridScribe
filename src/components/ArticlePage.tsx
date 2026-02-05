import { useState, useEffect } from 'react';
import { ArrowLeft, Globe, Loader2, AlertCircle } from 'lucide-react';
import type { SearchResultItem } from '../types/api';
import { getArticleContent } from '../api/apirequests';

interface ArticlePageProps {
  article: SearchResultItem; // Метаданные, которые у нас уже есть
  onBack: () => void;
}

export default function ArticlePage({ article, onBack }: ArticlePageProps) {
  // Состояние для полного текста
  const [content, setContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // При открытии страницы загружаем текст с S3
  useEffect(() => {
    let isMounted = true;

    const fetchContent = async () => {
      try {
        setLoading(true);
        const data = await getArticleContent(article.uuid_);
        if (isMounted) {
          setContent(data.content);
        }
      } catch (err) {
        if (isMounted) {
          setError('Failed to load article content.');
          console.error(err);
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchContent();

    return () => { isMounted = false; };
  }, [article.uuid_]);

  // Простая функция для разбивки текста (если это Markdown, в будущем лучше использовать react-markdown)
  const formatText = (text: string) => {
    return text.split('\n').filter(para => para.trim());
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="max-w-4xl mx-auto px-4 py-8">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-8 transition-colors group"
        >
          <ArrowLeft className="w-5 h-5 group-hover:-translate-x-1 transition-transform" />
          <span className="font-medium">Back to search</span>
        </button>

        <article className="bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
          <div className="px-8 py-12 md:px-12 md:py-16">
            
            {/* Header: Данные берем из пропсов (они доступны сразу) */}
            <header className="mb-8 pb-8 border-b border-slate-200">
              <h1 className="text-4xl md:text-5xl font-bold text-slate-900 mb-6 leading-tight">
                {article.title || 'Untitled Article'}
              </h1>

              <div className="flex flex-wrap items-center gap-4 text-slate-600">
                {article.link && (
                  <a
                    href={article.link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-blue-600 hover:text-blue-700 transition-colors"
                  >
                    <Globe className="w-5 h-5" />
                    <span className="text-sm font-medium">View source</span>
                  </a>
                )}
                {/* Можно добавить отображение скора, если нужно */}
                <span className="px-3 py-1 bg-green-50 text-green-700 text-sm rounded-full font-medium">
                   Match: {Math.round(article.score * 100)}%
                </span>
              </div>
            </header>

            {/* Аннотация (доступна сразу) */}
            {article.annotation && (
              <div className="mb-8 p-6 bg-slate-50 rounded-xl border-l-4 border-blue-500">
                <p className="text-lg text-slate-700 leading-relaxed italic">
                  {article.annotation}
                </p>
              </div>
            )}

            {/* Основной контент (загружается асинхронно) */}
            <div className="prose prose-lg max-w-none">
              
              {loading && (
                <div className="flex flex-col items-center justify-center py-12 text-slate-400">
                  <Loader2 className="w-10 h-10 animate-spin mb-4" />
                  <p>Loading full content from vault...</p>
                </div>
              )}

              {error && (
                <div className="flex items-center gap-3 p-4 bg-red-50 text-red-700 rounded-lg">
                  <AlertCircle className="w-6 h-6" />
                  <p>{error}</p>
                </div>
              )}

              {!loading && !error && content && (
                <div>
                   {formatText(content).map((paragraph, idx) => (
                    <p
                      key={idx}
                      className="text-slate-800 leading-relaxed mb-6 text-justify"
                    >
                      {paragraph}
                    </p>
                  ))}
                </div>
              )}

              {!loading && !error && !content && (
                <div className="text-center py-12">
                   <p className="text-slate-500 text-lg">
                     Article content is empty.
                   </p>
                </div>
              )}
            </div>
            
          </div>
        </article>
      </div>
    </div>
  );
}