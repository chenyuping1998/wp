export type SumoClip = {
 duration:number;
 fps:number;
 frames:number[][][];
 meshFrames:Record<string,number[][]>;
};
export type SumoCastData = {
 source:string;
 height:number;
 names:string[];
 meshes:Record<string,{uvs:number[];indices:number[]}>;
 clips:Record<string,SumoClip>;
};
