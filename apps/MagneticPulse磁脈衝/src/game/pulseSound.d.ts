export class PulseSound {
 constructor(url: string);
 prepare(): void;
 unlock(): void;
 setVolumes(music: number, effects: number, duck: number): void;
 cue(name: string, pan?: number, rate?: number, level?:number,
  timing?:{at:number;signal?:AbortSignal;loopFor?:number}): Promise<void>;
 presentationLead(): number;
 setTrack(name: 'bgm_main'|'bgm_freespin'): Promise<void>;
 dispose(): void;
}
