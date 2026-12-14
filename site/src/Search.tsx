import { Box, Paper } from '@mui/material';
import type React from 'react';
import { useState } from 'react';
import Filters from './Filters';
import type { SearchFilters } from './lemmaSearch';
import Results from './Results';

const Search: React.FC = () => {
  const [filters, setFilters] = useState<SearchFilters>({});

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Paper elevation={0}>
        <Filters onFiltersChange={setFilters} />
      </Paper>

      <Paper elevation={0}>
        <Results filters={filters} />
      </Paper>
    </Box>
  );
};

export default Search;
