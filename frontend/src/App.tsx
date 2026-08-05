import { useState } from "react";
import SearchPage from "./components/SearchPage";
import ArticlePage from "./components/ArticlePage";
import type { SearchResultItem } from "./types/api";

export default function App() {
  // 1. Состояние навигации
  const [selectedArticle, setSelectedArticle] =
    useState<SearchResultItem | null>(null);

  // 2. Состояние для КЭШИРОВАНИЯ поиска (чтобы оно жило, пока живо приложение)
  const [cachedResults, setCachedResults] = useState<SearchResultItem[]>([]);
  const [cachedQuery, setCachedQuery] = useState<string>("");
  const [hasSearchedBefore, setHasSearchedBefore] = useState(false);

  // Обработчик: когда пользователь успешно что-то нашел в SearchPage
  const handleSearchSuccess = (query: string, results: SearchResultItem[]) => {
    setCachedQuery(query);
    setCachedResults(results);
    setHasSearchedBefore(true);
  };

  const handleArticleClick = (
    uuid: string,
    currentArticles: SearchResultItem[],
  ) => {
    const foundArticle = currentArticles.find((a) => a.uuid_ === uuid);
    if (foundArticle) setSelectedArticle(foundArticle);
  };

  const handleBack = () => {
    setSelectedArticle(null);
  };

  if (selectedArticle) {
    return <ArticlePage article={selectedArticle} onBack={handleBack} />;
  }

  return (
    <SearchPage
      // 3. Передаем сохраненные данные обратно в компонент
      initialQuery={cachedQuery}
      initialResults={cachedResults}
      initialHasSearched={hasSearchedBefore}
      onSearchSuccess={handleSearchSuccess} // Функция для сохранения новых результатов
      onArticleClick={handleArticleClick}
    />
  );
}
