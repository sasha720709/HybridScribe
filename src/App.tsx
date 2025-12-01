import { useState, useEffect } from 'react';
import SearchPage from './components/SearchPage';
import ArticlePage from './components/ArticlePage';
import type { Article } from './types/article';

type View = 'search' | 'article';

function App() {
  const [view, setView] = useState<View>('search');
  const [selectedArticleId, setSelectedArticleId] = useState<string | null>(null);
  const [articles, setArticles] = useState<Article[]>([]);

  const handleArticleClick = (articleId: string, searchResults: Article[]) => {
    setArticles(searchResults);
    setSelectedArticleId(articleId);
    setView('article');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleBackToSearch = () => {
    setView('search');
    setSelectedArticleId(null);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const selectedArticle = selectedArticleId
    ? articles.find(a => a.id === selectedArticleId)
    : null;

  return (
    <>
      {view === 'search' && (
        <SearchPage onArticleClick={handleArticleClick} />
      )}

      {view === 'article' && selectedArticle && (
        <ArticlePage
          article={selectedArticle}
          onBack={handleBackToSearch}
        />
      )}
    </>
  );
}

export default App;
