import { Download, OpenInNew } from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Divider,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import type React from 'react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { downloadCsv } from './rete';
import { resourcePageUrl } from './resource';
import type { SearchFilters, SearchResult } from './sparql';
import { hasFilters, searchBindings, searchWithFilters } from './sparql';

const SEARCH_DELAY_MS = 500;

interface ResultsProps {
  filters: SearchFilters;
}

const Results: React.FC<ResultsProps> = ({ filters }) => {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const debounceTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const performSearch = useCallback(async (searchFilters: SearchFilters) => {
    setError(null);
    if (!hasFilters(searchFilters)) {
      setResults([]);
      return;
    }

    setLoading(true);
    try {
      const searchResults = await searchWithFilters(searchFilters);
      setResults(searchResults);
    } catch (error) {
      console.error('Search failed:', error);
      setError(error instanceof Error ? error.message : String(error));
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (debounceTimeoutRef.current) {
      clearTimeout(debounceTimeoutRef.current);
    }

    debounceTimeoutRef.current = setTimeout(() => {
      performSearch(filters);
    }, SEARCH_DELAY_MS);

    return () => {
      if (debounceTimeoutRef.current) {
        clearTimeout(debounceTimeoutRef.current);
      }
    };
  }, [filters, performSearch]);

  const openLemmaPage = (subject: string) => {
    window.open(resourcePageUrl(subject), '_blank', 'noopener,noreferrer');
  };

  const handleDownloadCsv = async () => {
    try {
      downloadCsv(await searchBindings(filters), 'ligre-lemmas.csv');
    } catch (error) {
      console.error('CSV download failed:', error);
    }
  };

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
          Search Results {results.length > 0 && `(${results.length})`}
        </Typography>
        <Button
          variant="outlined"
          size="small"
          startIcon={<Download />}
          onClick={handleDownloadCsv}
          disabled={results.length === 0}
          sx={{ fontSize: '0.75rem', py: 0.5 }}
        >
          download csv file
        </Button>
      </Box>
      <Divider sx={{ mb: 2 }} />

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : error ? (
        <Alert severity="error">{error}</Alert>
      ) : results.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {hasFilters(filters)
            ? 'No results found'
            : 'Enter search criteria to see results'}
        </Typography>
      ) : (
        <TableContainer component={Paper} elevation={0}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell sx={{ width: '48px' }}></TableCell>
                <TableCell>Written Representations</TableCell>
                <TableCell>POS</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {results.map((result, index) => (
                <TableRow key={`${result.subject}-${index}`}>
                  <TableCell sx={{ width: '48px' }}>
                    <IconButton
                      size="small"
                      onClick={() => openLemmaPage(result.subject)}
                      title={result.subject}
                    >
                      <OpenInNew fontSize="small" />
                    </IconButton>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">{result.wrs}</Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">{result.pos}</Typography>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Box>
  );
};

export default Results;
