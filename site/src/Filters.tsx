import { ContentCopy } from '@mui/icons-material';
import { Box, Button, Divider, Typography } from '@mui/material';
import type React from 'react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import type { SearchFilters } from './sparql';
import {
  generateSparqlQuery,
  getGenderOptions,
  getPosOptions,
} from './sparql';
import FilterRegexp from './FilterRegexp';
import FilterSelect from './FilterSelect';

interface FiltersProps {
  onFiltersChange: (filters: SearchFilters) => void;
}

const Filters: React.FC<FiltersProps> = ({ onFiltersChange }) => {
  const [lemma, setLemma] = useState<string>('');
  const [pos, setPos] = useState<string>('');
  const [gender, setGender] = useState<string>('');

  const filters: SearchFilters = useMemo(
    () => ({
      lemma: lemma || undefined,
      pos: pos || undefined,
      gender: gender || undefined,
    }),
    [lemma, pos, gender],
  );

  useEffect(() => {
    onFiltersChange(filters);
  }, [filters, onFiltersChange]);

  const handleCopySparql = async () => {
    try {
      await navigator.clipboard.writeText(generateSparqlQuery(filters));
    } catch (error) {
      console.error('Failed to copy SPARQL query:', error);
    }
  };

  const fetchPosOptions = useCallback(() => getPosOptions(), []);

  const fetchGenderOptions = useCallback(() => getGenderOptions(), []);

  return (
    <Box sx={{ p: 3 }}>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 2,
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          Search Filters
        </Typography>
        <Button
          variant="outlined"
          size="small"
          startIcon={<ContentCopy />}
          onClick={handleCopySparql}
          disabled={!lemma && !pos && !gender}
          sx={{ fontSize: '0.75rem', py: 0.5 }}
        >
          copy sparql query
        </Button>
      </Box>
      <Divider sx={{ mb: 3 }} />

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: 2,
        }}
      >
        <FilterRegexp
          label="Lemma (regexp)"
          value={lemma}
          onChange={setLemma}
        />
        <FilterSelect
          label="POS"
          value={pos}
          fetchOptions={fetchPosOptions}
          onChange={setPos}
        />

        <FilterSelect
          label="Gender"
          value={gender}
          fetchOptions={fetchGenderOptions}
          onChange={setGender}
        />
      </Box>
    </Box>
  );
};

export default Filters;
