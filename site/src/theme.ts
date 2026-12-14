import { createTheme } from '@mui/material/styles';

const theme = (mode: 'light' | 'dark') =>
  createTheme({
    palette: { mode },
    typography: {
      h1: { fontWeight: 700, fontSize: '2.25rem', letterSpacing: '-0.025em' },
    },
    shape: { borderRadius: 12 },
    components: {
      MuiButton: {
        styleOverrides: {
          root: { fontWeight: 500, borderRadius: 8, padding: '8px 16px' },
        },
      },
    },
  });

export const lightTheme = theme('light');
export const darkTheme = theme('dark');
