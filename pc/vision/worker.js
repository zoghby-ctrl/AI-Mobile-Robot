faceapi.env.setEnv({
  Canvas:OffscreenCanvas, CanvasRenderingContext2D:OffscreenCanvasRenderingContext2D,
  Image:class {}, Video:class {}, ImageData, createCanvasElement:()=>new OffscreenCanvas(1,1)
});
const bytes = text => Uint8Array.from(atob(text), c=>c.charCodeAt(0));
async function init() {
  const paths = {};
  for (const [file, data] of Object.entries(wasm)) {
    paths[file] = URL.createObjectURL(new Blob([bytes(data)],{type:'application/wasm'}));
    delete wasm[file];
  }
  faceapi.tf.setWasmPaths(paths);
  try {
    if (!await faceapi.tf.setBackend('wasm')) throw Error('No WASM');
  } catch {
    await faceapi.tf.setBackend('cpu');
  }
  await faceapi.tf.ready();
  for (const [key, [spec, data]] of Object.entries(models)) {
    const weights = faceapi.tf.io.decodeWeights(bytes(data).buffer, spec);
    faceapi.nets[key].loadFromWeightMap(weights);
    delete models[key];
  }
  postMessage({backend:faceapi.tf.getBackend()});
}
init().catch(err => postMessage({error:String(err.stack || err)}));
onmessage = async ({data:{pixels,recognize}}) => {
  try {
    const sample = new OffscreenCanvas(pixels.width,pixels.height);
    sample.getContext('2d',{willReadFrequently:true}).putImageData(pixels,0,0);
    const task = faceapi.detectAllFaces(sample,new faceapi.TinyFaceDetectorOptions({
      inputSize:320, scoreThreshold:.4
    }));
    const infer = detector => recognize ? detector.withFaceLandmarks(true).withFaceDescriptors() : detector;
    let faces = await infer(task);
    if (!faces.length) {
      const backup = new faceapi.TinyFaceDetectorOptions({inputSize:224, scoreThreshold:.4});
      faces = await infer(faceapi.detectAllFaces(sample,backup));
    }
    const results = faces.map(face => {
      const {score,box:{x,y,width,height}} = face.detection || face;
      return {descriptor:face.descriptor,detection:{score,box:{x,y,width,height}}};
    });
    postMessage({results});
  } catch(err) { postMessage({error:String(err.stack || err)}); }
};
