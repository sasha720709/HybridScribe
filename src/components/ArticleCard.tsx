import { ArrowRight, Activity } from 'lucide-react'; // Заменили Calendar на Activity (или Percent)
import type { SearchResultItem } from '../types/api'; // Используем новый тип

interface ArticleCardProps {
  // Теперь принимаем элемент результата поиска
  article: SearchResultItem; 
  onClick: () => void;
}

export default function ArticleCard({ article, onClick }: ArticleCardProps) {
  
  // Функция для красивого отображения скора (0.95 -> 95%)
  const formatScore = (score: number) => {
    return `${Math.round(score * 100)}% match`;
  };

  return (
    <article
      onClick={onClick}
      className="bg-white rounded-xl shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer border border-slate-200 overflow-hidden group"
    >
      <div className="p-6">
        {/* Вместо даты показываем релевантность (Score) */}
        <div className="flex items-center gap-2 text-sm text-blue-600 font-medium mb-3">
          <Activity className="w-4 h-4" />
          <span>{formatScore(article.score)}</span>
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
          <div className="flex items-center gap-2 text-sm text-slate-600 font-medium group-hover:text-blue-600 group-hover:gap-3 transition-all">
            <span>Read article</span>
            <ArrowRight className="w-4 h-4" />
          </div>

          {/* Блок с keywords убран, так как API их не возвращает. 
            Если вы добавите их на бэкенде позже, раскомментируйте этот код, 
            добавив поле keywords в SearchResultItem.
          */}
          
          {/* Отображаем ссылку источника для красоты, если есть */}
          {article.link && (
             <span className="text-xs text-slate-400 truncate max-w-[150px]">
               {new URL(article.link).hostname}
             </span>
          )}
        </div>
      </div>
    </article>
  );
}