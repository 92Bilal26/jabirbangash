const KEY='jb-library-state-v1';
const blank=()=>({favorites:[],later:[],history:[],completed:[],progress:{},lastVideo:null,theme:'dark',language:'en'});
export function readState(){try{return {...blank(),...JSON.parse(localStorage.getItem(KEY)||'{}')}}catch{return blank()}}
export function writeState(state){localStorage.setItem(KEY,JSON.stringify(state))}
export function toggleList(state,list,id){const values=new Set(state[list]||[]);values.has(id)?values.delete(id):values.add(id);state[list]=[...values];writeState(state);return values.has(id)}
