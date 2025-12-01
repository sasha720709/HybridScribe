import { ArrowLeft, Calendar, Globe } from 'lucide-react';
import type { Article } from '../types/article';

interface ArticlePageProps {
  article: Article;
  onBack: () => void;
}

export default function ArticlePage({ article, onBack }: ArticlePageProps) {
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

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
            <header className="mb-8 pb-8 border-b border-slate-200">
              <h1 className="text-4xl md:text-5xl font-bold text-slate-900 mb-6 leading-tight">
                {article.title || 'Untitled Article'}
              </h1>

              <div className="flex flex-wrap items-center gap-4 text-slate-600">
                <div className="flex items-center gap-2">
                  <Calendar className="w-5 h-5" />
                  <time className="text-sm">{formatDate(article.published_at)}</time>
                </div>

                {article.url && (
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-blue-600 hover:text-blue-700 transition-colors"
                  >
                    <Globe className="w-5 h-5" />
                    <span className="text-sm font-medium">View original</span>
                  </a>
                )}
              </div>

              {article.keywords && article.keywords.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-6">
                  {article.keywords.map((keyword, idx) => (
                    <span
                      key={idx}
                      className="px-3 py-1 bg-blue-50 text-blue-700 text-sm rounded-lg font-medium"
                    >
                      {keyword}
                    </span>
                  ))}
                </div>
              )}
            </header>

            {article.annotation && (
              <div className="mb-8 p-6 bg-slate-50 rounded-xl border-l-4 border-blue-500">
                <p className="text-lg text-slate-700 leading-relaxed italic">
                  {article.annotation}
                </p>
              </div>
            )}

            {article.text_full ? (
              <div className="prose prose-lg max-w-none">
                {formatText(article.text_full).map((paragraph, idx) => (
                  <p
                    key={idx}
                    className="text-slate-800 leading-relaxed mb-6 text-justify"
                  >
                    {paragraph}
                  </p>
                ))}
              </div>
            ) : (
              <div className="text-center py-12">
                <p className="text-slate-500 text-lg">
                  Article content is not available
                </p>
              </div>
            )}
          </div>
        </article>
      </div>
    </div>
  );
}
