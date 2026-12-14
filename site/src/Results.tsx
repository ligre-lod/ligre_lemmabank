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
import { useEffect, useState } from 'react';
import { findLemmas, hasFilters, type SearchFilters, toSearchResults } from './lemmaSearch';
import { downloadCsv, type SparqlResponse } from './rete';
import { resourcePageUrl } from './resource';

const SEARCH_DELAY_MS = 500;

interface ResultsProps {
  filters: SearchFilters;
}

const Results: React.FC<ResultsProps> = ({ filters }) => {
  const [response, setResponse] = useState<SparqlResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const results = response ? toSearchResults(response) : [];

  useEffect(() => {
    let outdated = false;

    const search = async () => {
      setError(null);
      setResponse(null);
      if (!hasFilters(filters)) {
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const found = await findLemmas(filters);
        if (!outdated) setResponse(found);
      } catch (reason) {
        console.error('Search failed:', reason);
        if (!outdated) setError(reason instanceof Error ? reason.message : String(reason));
      } finally {
        if (!outdated) setLoading(false);
      }
    };

    const timeout = setTimeout(search, SEARCH_DELAY_MS);
    return () => {
      outdated = true;
      clearTimeout(timeout);
    };
  }, [filters]);

  const openLemmaPage = (iri: string) => {
    window.open(resourcePageUrl(iri), '_blank', 'noopener,noreferrer');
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
          onClick={() => response && downloadCsv(response, 'ligre-lemmas.csv')}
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
              {results.map((result) => (
                <TableRow key={result.iri}>
                  <TableCell sx={{ width: '48px' }}>
                    <IconButton
                      size="small"
                      onClick={() => openLemmaPage(result.iri)}
                      title={result.iri}
                    >
                      <OpenInNew fontSize="small" />
                    </IconButton>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">{result.writtenForms}</Typography>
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
