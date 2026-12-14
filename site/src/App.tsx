import {
  AppBar,
  Box,
  Container,
  CssBaseline,
  Toolbar,
  Typography,
} from '@mui/material';
import { ThemeProvider } from '@mui/material/styles';
import type React from 'react';
import { useState } from 'react';
import { sparqlInAddress } from './config';
import NavigationLinks from './NavigationLinks';
import ResourceView from './ResourceView';
import Search from './Search';
import Sparql from './Sparql';
import ThemeSwitcher from './ThemeSwitcher';
import { darkTheme, lightTheme } from './theme';

const App: React.FC = () => {
  const [isDarkMode, setIsDarkMode] = useState(() => {
    return window.matchMedia?.('(prefers-color-scheme: dark)')?.matches;
  });

  // ?iri=<IRI> shows a resource (w3id.org sends browsers there), /sparql or ?sparql the query page; otherwise the
  // search.
  // The former pages of the resources were at <IRI>.html, and people may have kept those addresses.
  const resourceIri = new URLSearchParams(window.location.search).get('iri')?.replace(/\.html$/, '');
  const sparql = sparqlInAddress();

  const toggleTheme = () => {
    setIsDarkMode(!isDarkMode);
  };

  return (
    <ThemeProvider theme={isDarkMode ? darkTheme : lightTheme}>
      <CssBaseline />
      <Box
        sx={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}
      >
        <AppBar position="static" elevation={0}>
          <Toolbar sx={{ justifyContent: 'center', py: 2 }}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h1" component="h1" sx={{ mb: 0.5 }}>
                LiGre Query Interface
              </Typography>
              <NavigationLinks />
            </Box>
            <ThemeSwitcher
              mode={isDarkMode ? 'dark' : 'light'}
              onToggleTheme={toggleTheme}
            />
          </Toolbar>
        </AppBar>

        <Container component="main" sx={{ flex: 1, py: 4, maxWidth: 'lg' }}>
          {resourceIri ? (
            <ResourceView iri={resourceIri} />
          ) : sparql !== null ? (
            <Sparql initialQuery={sparql} />
          ) : (
            <Search />
          )}
        </Container>
      </Box>
    </ThemeProvider>
  );
};

export default App;
