import { Download, PlayArrow } from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  MenuItem,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import type React from 'react';
import { useCallback, useEffect, useState } from 'react';
import { Value } from './ResourceView';
import { downloadCsv, query, type SparqlResponse } from './rete';

const SHOWN_ROWS = 500;

// The example queries in queries/, which are also in the .rete file.
const files = import.meta.webpackContext('../../queries', { regExp: /\.rq$/ });
const EXAMPLES = files.keys().map((path) => ({
  title: path.replace(/^.*\/\d+_|\.rq$/g, '').replace(/_/g, ' '),
  text: (files(path) as string).trim(),
}));

const Sparql: React.FC<{ initialQuery: string }> = ({ initialQuery }) => {
  const [text, setText] = useState(initialQuery || EXAMPLES[0].text);
  const [response, setResponse] = useState<SparqlResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  const run = useCallback(async (sparql: string) => {
    setRunning(true);
    setError(null);
    setResponse(null);
    // The address of the page is a link to the query.
    window.history.replaceState(null, '', `?${new URLSearchParams({ sparql })}`);
    try {
      setResponse(await query(sparql));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setRunning(false);
    }
  }, []);

  useEffect(() => {
    if (initialQuery) run(initialQuery);
  }, [initialQuery, run]);

  const rows = response?.results.bindings ?? [];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Paper elevation={0} sx={{ p: 3, display: 'flex', flexDirection: 'column', gap: 2 }}>
        <TextField
          select
          size="small"
          label="Example queries"
          value={EXAMPLES.find((example) => example.text === text)?.title ?? ''}
          onChange={(event) => setText(EXAMPLES.find(({ title }) => title === event.target.value)?.text ?? text)}
        >
          {EXAMPLES.map(({ title }) => (
            <MenuItem key={title} value={title}>
              {title}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          multiline
          minRows={10}
          maxRows={30}
          label="SPARQL query"
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !running) run(text);
          }}
          slotProps={{ htmlInput: { spellCheck: false, style: { fontFamily: 'monospace', fontSize: '0.875rem' } } }}
        />
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Button variant="contained" startIcon={<PlayArrow />} onClick={() => run(text)} disabled={running || !text.trim()}>
            Run query
          </Button>
          <Typography variant="body2" color="text.secondary">
            The query runs in your browser, on the latest release of LiGre.
          </Typography>
        </Box>
      </Paper>

      {running && (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      )}
      {error && <Alert severity="error">{error}</Alert>}
      {response && (
        <Paper elevation={0} sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6" sx={{ fontWeight: 600 }}>
              Results ({rows.length}){rows.length > SHOWN_ROWS && `, the first ${SHOWN_ROWS} shown`}
            </Typography>
            <Button
              variant="outlined"
              size="small"
              startIcon={<Download />}
              onClick={() => downloadCsv(response, 'ligre-results.csv')}
              disabled={rows.length === 0}
              sx={{ fontSize: '0.75rem', py: 0.5 }}
            >
              download csv file
            </Button>
          </Box>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  {response.head.vars.map((name) => (
                    <TableCell key={name}>{name}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {rows.slice(0, SHOWN_ROWS).map((row, index) => (
                  <TableRow key={index}>
                    {response.head.vars.map((name) => (
                      <TableCell key={name}>{row[name] && <Value term={row[name]} labels={{}} />}</TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Paper>
      )}
    </Box>
  );
};

export default Sparql;
