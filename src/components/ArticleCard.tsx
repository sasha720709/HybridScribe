import { Calendar, ArrowRight } from 'lucide-react';
import type { Article } from '../types/article';

interface ArticleCardProps {
  article: Article;
  onClick: () => void;
}

export default function ArticleCard({ article, onClick }: ArticleCardProps) {
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  return (
    <article
      onClick={onClick}
      className="bg-white rounded-xl shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer border border-slate-200 overflow-hidden group"
    >
      <div className="p-6">
        <div className="flex items-center gap-2 text-sm text-slate-500 mb-3">
          <Calendar className="w-4 h-4" />
          <time>{formatDate(article.published_at)}</time>
        </div>

        <h2 className="text-2xl font-bold text-slate-900 mb-3 group-hover:text-blue-600 transition-colors line-clamp-2">
          {article.title || 'Untitled Article'}
        </h2>

        {article.annotation && (
          <p className="text-slate-700 leading-relaxed mb-4 line-clamp-3">
            {article.annotation}
          </p>
        )}

        <div className="flex items-center justify-between mt-4 pt-4 border-t border-slate-100">
          <div className="flex items-center gap-2 text-sm text-blue-600 font-medium group-hover:gap-3 transition-all">
            <span>Read article</span>
            <ArrowRight className="w-4 h-4" />
          </div>

          {article.keywords && article.keywords.length > 0 && (
            <div className="flex gap-2">
              {article.keywords.slice(0, 3).map((keyword, idx) => (
                <span
                  key={idx}
                  className="px-2 py-1 bg-slate-100 text-slate-600 text-xs rounded-lg"
                >
                  {keyword}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
