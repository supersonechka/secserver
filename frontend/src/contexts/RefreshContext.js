import { createContext, useContext, useState, useCallback } from 'react';

const RefreshContext = createContext(null);

export const RefreshProvider = ({ children }) => {
  const [refreshList, setRefreshList] = useState(0);
  const [refreshStatistics, setRefreshStatistics] = useState(0);
  const [refreshIncidents, setRefreshIncidents] = useState(0);
  const [refreshPasses, setRefreshPasses] = useState(0);
  const [refreshAccessEvents, setRefreshAccessEvents] = useState(0);

  const triggerListRefresh = useCallback(() => {
    setRefreshList((n) => n + 1);
  }, []);

  const triggerStatisticsRefresh = useCallback(() => {
    setRefreshStatistics((n) => n + 1);
  }, []);

  const triggerIncidentsRefresh = useCallback(() => {
    setRefreshIncidents((n) => n + 1);
  }, []);

  const triggerPassesRefresh = useCallback(() => {
    setRefreshPasses((n) => n + 1);
  }, []);

  const triggerAccessEventsRefresh = useCallback(() => {
    setRefreshAccessEvents((n) => n + 1);
  }, []);

  return (
    <RefreshContext.Provider
      value={{
        refreshList,
        refreshStatistics,
        refreshIncidents,
        refreshPasses,
        refreshAccessEvents,
        triggerListRefresh,
        triggerStatisticsRefresh,
        triggerIncidentsRefresh,
        triggerPassesRefresh,
        triggerAccessEventsRefresh,
      }}
    >
      {children}
    </RefreshContext.Provider>
  );
};

export const useRefresh = () => useContext(RefreshContext);
