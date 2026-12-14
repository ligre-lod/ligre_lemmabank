import { ArrowBack, OpenInNew } from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Divider,
  Link,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableRow,
  Typography,
} from '@mui/material';
import type React from 'react';
import { useEffect, useState } from 'react';
import { LIGRE, siteFileUrl } from './config';
import type { SparqlTerm } from './rete';
import {
  compact,
  describe,
  INCOMING_LIMIT,
  isQueryableIri,
  lsjUrl,
  type Resource,
  resourcePageUrl,
  type Statement,
  turtleUrl,
} from './resource';

interface ResourceViewProps {
  iri: string;
}

export const IriLink: React.FC<{ iri: string; labels: Record<string, string> }> = ({
  iri,
  labels,
}) => {
  const label = labels[iri];
  if (iri.startsWith(LIGRE)) {
    return (
      <Link href={resourcePageUrl(iri)} title={iri}>
        {label ?? compact(iri)}
      </Link>
    );
  }
  return (
    <Link href={iri} target="_blank" rel="noopener noreferrer" title={iri}>
      {label ?? compact(iri)}
      <OpenInNew sx={{ fontSize: '0.8em', ml: 0.5, verticalAlign: 'middle' }} />
    </Link>
  );
};

export const Value: React.FC<{ term: SparqlTerm; labels: Record<string, string> }> = ({
  term,
  labels,
}) => {
  if (term.type === 'uri') return <IriLink iri={term.value} labels={labels} />;
  if (term.type === 'bnode') return <Typography component="span" color="text.secondary">[ ]</Typography>;
  return (
    <span>
      {term.value}
      {(term['xml:lang'] || term.datatype) && (
        <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 0.75 }}>
          {term['xml:lang'] ? `@${term['xml:lang']}` : compact(term.datatype as string)}
        </Typography>
      )}
    </span>
  );
};

const Statements: React.FC<{ statements: Statement[]; labels: Record<string, string> }> = ({
  statements,
  labels,
}) => (
  <Table size="small">
    <TableBody>
      {statements.map((statement, index) => (
        <TableRow key={`${statement.predicate}-${statement.value.value}-${index}`}>
          <TableCell sx={{ width: '30%', verticalAlign: 'top' }}>
            <IriLink iri={statement.predicate} labels={{}} />
          </TableCell>
          <TableCell>
            {statement.nested.length > 0 ? (
              <Statements statements={statement.nested} labels={labels} />
            ) : (
              <Value term={statement.value} labels={labels} />
            )}
          </TableCell>
        </TableRow>
      ))}
    </TableBody>
  </Table>
);

const ResourceView: React.FC<ResourceViewProps> = ({ iri }) => {
  const [resource, setResource] = useState<Resource | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isQueryableIri(iri)) {
      setError(`${iri} is not an IRI`);
      return;
    }
    describe(iri)
      .then(setResource)
      .catch((reason) => setError(reason instanceof Error ? reason.message : String(reason)));
  }, [iri]);

  const lsj = resource && lsjUrl(resource);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      {/* React puts this in the head of the page: it tells programs where the same data is in Turtle. */}
      {iri.startsWith(LIGRE) && <link rel="alternate" type="text/turtle" href={turtleUrl(iri)} />}
      <Link href={siteFileUrl('')} sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5 }}>
        <ArrowBack fontSize="small" /> Search
      </Link>
      <Paper elevation={0} sx={{ p: 3 }}>
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          {resource?.labels[iri] ?? compact(iri)}
          {lsj && (
            <Button
              href={lsj}
              target="_blank"
              rel="noopener noreferrer"
              size="small"
              variant="outlined"
              endIcon={<OpenInNew />}
              title="Look this word up in LSJ, on Logeion"
              sx={{ ml: 1.5 }}
            >
              LSJ
            </Button>
          )}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ wordBreak: 'break-all', mb: 2 }}>
          {iri}
          {iri.startsWith(LIGRE) && (
            <Link href={turtleUrl(iri)} sx={{ ml: 1.5 }}>
              Turtle
            </Link>
          )}
        </Typography>
        <Divider sx={{ mb: 2 }} />
        {error ? (
          <Alert severity="error">{error}</Alert>
        ) : !resource ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : resource.outgoing.length === 0 && resource.incomingCount === 0 ? (
          <Typography variant="body2" color="text.secondary">
            The LiGre Knowledge Base has no statements about this resource.
          </Typography>
        ) : (
          <TableContainer>
            <Statements statements={resource.outgoing} labels={resource.labels} />
          </TableContainer>
        )}
      </Paper>
      {resource && resource.incomingCount > 0 && (
        <Paper elevation={0} sx={{ p: 3 }}>
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            Linked from ({resource.incomingCount})
          </Typography>
          {resource.incomingCount > INCOMING_LIMIT && (
            <Typography variant="body2" color="text.secondary">
              The first {INCOMING_LIMIT} are shown.
            </Typography>
          )}
          <Divider sx={{ my: 2 }} />
          <TableContainer>
            <Table size="small">
              <TableBody>
                {resource.incoming.map(({ subject, predicate }) => (
                  <TableRow key={`${subject}-${predicate}`}>
                    <TableCell sx={{ width: '30%' }}>
                      <IriLink iri={predicate} labels={{}} />
                    </TableCell>
                    <TableCell>
                      <IriLink iri={subject} labels={resource.labels} />
                    </TableCell>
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

export default ResourceView;
