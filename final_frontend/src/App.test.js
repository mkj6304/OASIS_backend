
import React from 'react';
import { render, screen } from '@testing-library/react';

// Mock pages to isolate the application shell from page dependencies.
jest.mock('./pages/LandingPage', () => () => <div>Landing Page</div>);
jest.mock('./pages/LoginPage', () => () => <div>Login Page</div>);
jest.mock('./pages/DashboardPage', () => () => <div>Dashboard Page</div>);
jest.mock('./pages/SettingsPage', () => () => <div>Settings Page</div>);
jest.mock('./pages/DocsPage', () => () => <div>Docs Page</div>);
jest.mock('./pages/HarborAIPage', () => () => <div>Harbor AI Page</div>);

import App from './App';

test('renders the OASIS application shell and Home navigation', () => {
  render(<App />);

  expect(screen.getByText('OASIS')).toBeInTheDocument();

  expect(
    screen.getByRole('link', { name: 'Home' })
  ).toHaveAttribute('href', '/');

  expect(screen.getByText('Landing Page')).toBeInTheDocument();
});
