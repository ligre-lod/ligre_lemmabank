import {
  Box,
  Button,
  Link,
  Menu,
  MenuItem,
  CircularProgress,
} from '@mui/material';
import { ArrowDropDown } from '@mui/icons-material';
import React, { useEffect, useState, useCallback } from 'react';
import { RETE_URL, SPARQL_PAGE, siteFileUrl } from './config';

interface GitHubRepo {
  name: string;
  html_url: string;
  homepage: string | null;
  description: string | null;
  topics: string[];
}

interface MenuItemData {
  label: string;
  href: string;
  key?: string;
}

interface ButtonMenuProps {
  label: string;
  items: MenuItemData[];
  loading?: boolean;
  emptyMessage?: string;
}

const ButtonMenu: React.FC<ButtonMenuProps> = ({
  label,
  items,
  loading = false,
  emptyMessage = 'No items found',
}) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

  const handleClick = useCallback((event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  }, []);

  const handleClose = useCallback(() => {
    setAnchorEl(null);
  }, []);

  return (
    <>
      <Button
        onClick={handleClick}
        endIcon={<ArrowDropDown />}
        sx={{
          color: 'inherit',
          textTransform: 'none',
          fontSize: '0.875rem',
          opacity: 0.8,
          minWidth: 'auto',
          padding: '0 4px',
          '&:hover': {
            opacity: 1,
            backgroundColor: 'transparent',
          },
        }}
      >
        {label}
      </Button>
      <Menu
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        anchorOrigin={{
          vertical: 'bottom',
          horizontal: 'center',
        }}
        transformOrigin={{
          vertical: 'top',
          horizontal: 'center',
        }}
      >
        {loading ? (
          <MenuItem disabled>
            <CircularProgress size={20} sx={{ mr: 1 }} />
            Loading...
          </MenuItem>
        ) : items.length === 0 ? (
          <MenuItem disabled>{emptyMessage}</MenuItem>
        ) : (
          items.map((item) => (
            <MenuItem
              key={item.key || item.href}
              component="a"
              href={item.href}
              target="_blank"
              rel="noopener noreferrer"
              onClick={handleClose}
            >
              {item.label}
            </MenuItem>
          ))
        )}
      </Menu>
    </>
  );
};

const NavigationLink: React.FC<{ href: string; children: React.ReactNode }> = ({ href, children }) => (
  <Link
    href={href}
    sx={{
      color: 'inherit',
      textDecoration: 'none',
      fontSize: '0.875rem',
      opacity: 0.8,
      '&:hover': { opacity: 1, textDecoration: 'underline' },
    }}
  >
    {children}
  </Link>
);

const NavigationLinks: React.FC = () => {
  const [ligreTools, setLigreTools] = useState<GitHubRepo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchLigreTools = async () => {
      try {
        const response = await fetch('https://api.github.com/users/LiGre-LOD/repos');
        if (!response.ok) {
          throw new Error('Failed to fetch repositories');
        }
        const repos: GitHubRepo[] = await response.json();
        const filteredRepos = repos.filter((repo) =>
          repo.topics.includes('ligre-toolkit')
        );
        filteredRepos.sort((a, b) => a.name.localeCompare(b.name));
        setLigreTools(filteredRepos);
      } catch (error) {
        console.error('Error fetching LiGre tools:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchLigreTools();
  }, []);

  const toolkitItems: MenuItemData[] = [
    { label: 'Download the knowledge base (.rete)', href: RETE_URL },
    ...ligreTools.map((repo) => ({
      label: repo.description || repo.name,
      href: repo.homepage || repo.html_url,
      key: repo.name,
    })),
  ];

  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 4 }}>
      <NavigationLink href="https://ligre-lod.github.io/">Back to Home</NavigationLink>
      <NavigationLink href={siteFileUrl('')}>Search</NavigationLink>
      <NavigationLink href={SPARQL_PAGE}>SPARQL</NavigationLink>
      <ButtonMenu
        label="LiGre Toolkit"
        items={toolkitItems}
        loading={loading}
        emptyMessage="No tools found"
      />
    </Box>
  );
};

export default NavigationLinks;
