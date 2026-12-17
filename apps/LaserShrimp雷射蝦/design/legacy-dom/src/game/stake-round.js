import { requestAuthenticate, requestBet, requestEndEvent, requestEndRound, requestReplay } from 'rgs-requests';
import { BET_MODES } from './math-config.js';
import { COLUMN_COUNT, ROW_COUNT, symbols } from './round.js';

export const WALLET_SCALE = 1_000_000;
const cellCount = COLUMN_COUNT * ROW_COUNT;
const validIndex = (index) => Number.isInteger(index) && index >= 0 && index < cellCount;
const validSymbol = (symbol) => Number.isInteger(symbol) && symbol >= 0 && symbol < symbols.length;

export function readStakeBook(round) {
  const events = round?.state ?? round?.events;
  if (!Array.isArray(events) || !events.length || events.some((spin, index) =>
    spin?.type !== 'spin' || spin.index !== index ||
    !Array.isArray(spin.board) || spin.board.length !== cellCount || !spin.board.every(validSymbol) ||
    !Array.isArray(spin.hits) || !spin.hits.every(({ index, symbol, factor }) =>
      validIndex(index) && validSymbol(symbol) && [2, 4, 8, 16].includes(factor)) ||
    !Array.isArray(spin.winningCells) || !spin.winningCells.every(validIndex) ||
    !Array.isArray(spin.wins) || !spin.wins.every(({ indices }) => Array.isArray(indices) && indices.every(validIndex)) ||
    !Number.isSafeInteger(spin.score) || spin.score < 0 ||
    Boolean(spin.nextBonus) !== (index < events.length - 1)
  )) throw new Error('Invalid Laser Shrimp round');
  return events;
}

function checked(response) {
  const code = response?.status?.statusCode;
  if (!response || response.error || (code && code !== 'SUCCESS')) throw new Error('Stake request failed');
  return response;
}

export function createStakeSession(params) {
  const replay = params.get('replay') === 'true';
  const rgsUrl = params.get('rgs_url');
  const sessionID = params.get('sessionID');
  if (!replay && !rgsUrl && !sessionID) return null;
  const wallet = { rgsUrl, sessionID };
  const language = 'en';
  return {
    replay,
    async load() {
      if (!rgsUrl) throw new Error('Missing Stake server');
      if (!replay) {
        if (!sessionID) throw new Error('Missing Stake session');
        return checked(await requestAuthenticate({ ...wallet, language }));
      }
      const [game, version, mode, event] = ['game', 'version', 'mode', 'event'].map((key) => params.get(key));
      if ([game, version, mode, event].some((part) => !part) ||
        !BET_MODES.some((item) => item.name === mode.toLowerCase())) throw new Error('Invalid replay link');
      const body = checked(await requestReplay({
        rgsUrl, language, game: encodeURIComponent(game), version: encodeURIComponent(version),
        mode: encodeURIComponent(mode), event: encodeURIComponent(event),
      }));
      return { round: { ...body, mode }, amount: Number(params.get('amount')), currency: params.get('currency') };
    },
    async play({ currency, amount, mode }) {
      return checked(await requestBet({ ...wallet, currency, amount: amount / WALLET_SCALE, mode }));
    },
    async mark(index) {
      checked(await requestEndEvent({ ...wallet, eventIndex: index }));
    },
    async end() {
      return checked(await requestEndRound(wallet));
    },
  };
}
