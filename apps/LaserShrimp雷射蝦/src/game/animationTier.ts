import { stateBet } from 'state-shared';

export const animationTier = () => stateBet.isTurbo ? stateBet.turboLevel : 0;
