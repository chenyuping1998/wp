import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { requestBet, requestEndEvent, requestEndRound } from 'rgs-requests';
import { stateBet, stateUrlDerived } from 'state-shared';
import { CAP, MODES } from './round.js';

const session = () => ({rgsUrl:stateUrlDerived.rgsUrl(),sessionID:stateUrlDerived.sessionID()});

function checked(response) {
  if (!response || response.error) throw new Error(response?.error?.message ?? 'Wallet request failed');
  if (response.balance) {
    stateBet.currency=response.balance.currency;
    stateBet.balanceAmount=response.balance.amount/API_AMOUNT_MULTIPLIER;
  }
  return response;
}

export async function openRound(mode) {
  const {round}=checked(await requestBet({...session(),currency:stateBet.currency,
    amount:stateBet.betAmount,mode:mode.name.toUpperCase()}));
  if (!round?.state?.length) throw new Error('Wallet response is missing round events');
  return round;
}

export function readRound(round,modeName) {
  const mode=(round?.mode || modeName || '').toLowerCase();
  const state=round?.state;
  const final=state?.at(-1);
  if (!MODES.some(item=>item.name===mode) || final?.type!=='finalWin' ||
      !Number.isInteger(final.amount) || final.amount<0 || final.amount>CAP) {
    throw new Error('Invalid Fjord Haul round');
  }
  const events=state.slice(0,-1);
  if (!events.length || final.index!==events.length ||
      events.some((event,index)=>event.type!=='spin' || event.index!==index || !Number.isInteger(event.paid)) ||
      events.reduce((total,event)=>total+event.paid,0)!==final.amount) {
    throw new Error('Round payout and events disagree');
  }
  return {mode,events,payoutMultiplier:final.amount};
}

export async function markEvent(index) {
  checked(await requestEndEvent({...session(),eventIndex:index}));
}

export async function closeRound() {
  checked(await requestEndRound(session()));
}
