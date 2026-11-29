import {
  BufferGeometry, Color, DataTexture, DynamicDrawUsage, Float32BufferAttribute,
  FloatType, InstancedBufferAttribute, InstancedMesh, NearestFilter, Object3D,
  RGBAFormat, ShaderMaterial, UniformsLib, UniformsUtils
} from 'three';

// Metres, +X towards the horse's nose. Each continuous ring is perpendicular
// to its centreline, so a shoulder, hock or elbow can change the silhouette.
const FRAMES = 24;
const SCALE = 8.2;
const TAU = Math.PI * 2;
const COAT = 0, POINT = 1, SILK = 2, CAP = 3, HOOF = 4, LEATHER = 5, WHITE = 6, SKIN = 7, EYE = 8;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function makePose(cycle, moving, driving, base) {
  const xyz = [], swatches = [], indices = [];
  // Section [forward, height, sideways, radius in profile, radius in width].
  function loft(rows, sides, swatch) {
    const start = xyz.length / 3;
    for (let r = 0; r < rows.length; r++) {
      const [x, y, z, radius, width] = rows[r];
      const before = rows[Math.max(0, r - 1)], after = rows[Math.min(rows.length - 1, r + 1)];
      const dx = after[0] - before[0], dy = after[1] - before[1];
      const inv = 1 / (Math.hypot(dx, dy) || 1);
      for (let j = 0; j < sides; j++) {
        const angle = j * TAU / sides, radial = radius * Math.cos(angle);
        xyz.push(x - dy * inv * radial, y + dx * inv * radial, z + width * Math.sin(angle));
        if (!base) continue;
        swatches.push(typeof swatch === 'number' ? swatch : swatch[r]);
        if (r + 1 === rows.length) continue;
        const a = start + sides * r + j, b = start + sides * r + (j + 1) % sides;
        indices.push(a, b, a + sides, b, b + sides, a + sides);
      }
    }
    if (base) {
      const last = start + sides * (rows.length - 1);
      for (let j = 1; j < sides - 1; j++) indices.push(start, start+j+1, start+j, last, last+j, last+j+1);
    }
  }
  const wave = Math.sin(TAU * cycle), pitch = moving * 0.07 * Math.sin(TAU * (cycle - 0.19));
  const lift = moving * (0.03 + 0.075 * Math.cos(TAU * (cycle - 0.77)));
  const nod = moving * (0.08 * wave + 0.028 * Math.sin(2 * TAU * cycle));
  const body = (x, y, z, r, w) => [x, y + lift + x * pitch, z, r, w];
  const neck = (x, y, z, r, w) => body(x, y + nod * clamp((x - 0.38) / 0.8, 0, 1.35), z, r, w);
  // Ribcage, loin, muscular quarters and brisket share a continuous silhouette.
  loft([body(-0.95,1.30,0,.09,.12),body(-.84,1.32,0,.27,.235),body(-.64,1.3,0,.34,.27),
    body(-.35,1.29,0,.285,.215),body(-.04,1.26,0,.29,.237),body(.24,1.28,0,.345,.276),
    body(.44,1.34,0,.33,.237),body(.60,1.35,0,.23,.15)], 8, COAT);
  loft([neck(.30,1.34,0,.22,.198),neck(.48,1.49,0,.25,.18),neck(.68,1.58,0,.205,.139),
    neck(.91,1.67,0,.15,.102),neck(1.03,1.70,0,.115,.089)], 7, COAT);
  loft([neck(.4,1.65,0,.045,.045),neck(.59,1.75,0,.066,.04),neck(.80,1.79,0,.048,.027),
    neck(1.02,1.815,0,.03,.024)], 5, POINT);
  loft([neck(.92,1.69,0,.094,.095),neck(1.04,1.695,0,.155,.135),neck(1.18,1.62,0,.114,.102),
    neck(1.34,1.526,0,.079,.080),neck(1.40,1.50,0,.067,.075)], 7, COAT);
  for (const side of [-1,1]) {
    loft([neck(1.017,1.779,side*.057,.050,.032),neck(.994,1.888,side*.063,.030,.021),
      neck(1.004,1.956,side*.075,.006,.005)], 4, COAT);
    loft([neck(1.072,1.718,side*.123,.018,.012),neck(1.103,1.711,side*.120,.014,.013)], 4, EYE);
  }
  const tail = moving * (.09 + .045 * wave);
  loft([body(-.85,1.47,0,.078,.075),body(-1.02,1.39+tail,0,.095,.062),
    body(-1.22,1.17+tail*2,0,.078,.058),body(-1.41,1.03+tail*2.7,0,.018,.014)], 6, POINT);

  // Hind–hind–fore–fore, with an airborne interval. The stance footprint
  // retreats along -X while the horse advances, and stays at sole height.
  function leg(front, side, offset) {
    const u = (cycle - offset + 1) % 1, stance = .205;
    const anchor = front ? .45 : -.68;
    let soleX, soleY = .072;
    if (u < stance) soleX = anchor + (.65 - 1.30 * u / stance);
    else {
      const t = (u - stance) / (1 - stance);
      // Endpoint tangents continue the backward speed of the grounded hoof.
      const v = Math.min(2.6, 1.30 * (1-stance) / stance);
      soleX = anchor - .65 + 1.30 * t*t*(3-2*t) - v*t*(1-t)*(1-2*t);
      soleY += (front ? .49 : .44) * Math.pow(Math.sin(Math.PI*t),1.4);
    }
    soleX = anchor + (soleX-anchor)*moving;
    soleY = .072 + (soleY-.072)*moving;
    const z = side * .185, baseY = 1.31 + lift + anchor * pitch;
    const topX = anchor + (front ? -.048 : .033), midX = topX + (front ? -.093 : .19) + (soleX-topX)*.18;
    const midY = baseY -.35 + (soleY-.072)*.12;
    const dx = soleX-midX, dy = soleY-midY, distance = Math.max(.001, Math.hypot(dx,dy));
    // Knee/hock solves a two-link leg in the sagittal plane. Hocks bend back,
    // foreknees bend forwards while the limb gathers under the barrel.
    const upper = front ? .49 : .46, lower = front ? .49 : .54;
    const a = clamp((upper*upper-lower*lower+distance*distance)/(2*distance),0,upper);
    const bend = Math.sqrt(Math.max(0,upper*upper-a*a)) * (front ? 1 : -1);
    const kx = midX + (a*dx-bend*dy)/distance, ky = midY + (a*dy+bend*dx)/distance;
    loft([[topX,baseY,z,front?.125:.154,.099],[midX,midY,z,front?.088:.116,.075],
      [kx,ky,z*.97,.059,.047],[soleX-.032,soleY+.11,z*.95,.039,.037],
      [soleX,soleY,z*.95,.043,.040]], 5, [COAT,COAT,POINT,POINT,POINT]);
    loft([[soleX-.048,soleY-.030,z*.95,.043,.048],[soleX+.022,soleY-.029,z*.95,.054,.058],
      [soleX+.085,soleY-.039,z*.95,.032,.055]], 5, HOOF);
  }
  leg(false,-1,0); leg(false,1,.128); leg(true,-1,.425); leg(true,1,.56);

  // A small raised saddle, crouched torso, bent arms, breeches and boots.
  loft([body(-.46,1.50,0,.055,.215),body(-.31,1.555,0,.073,.244),
    body(-.05,1.57,0,.069,.225),body(.06,1.56,0,.04,.19)], 6, LEATHER);
  const hips = -.31, hipY = 1.88+lift-moving*.027*wave;
  const reach = moving * (.018+driving*.062)*wave;
  const jockey = (x,y,z,r,w) => [x+reach*clamp((x-hips)/.46,0,1.2), hipY+y + (driving*.045-moving*.026)*wave,z,r,w];
  loft([jockey(-.38,-.046,0,.079,.102),jockey(-.27,.018,0,.098,.126),
    jockey(-.03,.05,0,.103,.131),jockey(.14,.09,0,.090,.131),
    jockey(.19,.10,0,.069,.073)], 6, SILK);
  loft([jockey(.15,.118,0,.073,.072),jockey(.23,.14,0,.102,.086),
    jockey(.299,.12,0,.077,.072)], 6, SKIN);
  loft([jockey(.123,.185,0,.055,.081),jockey(.213,.217,0,.075,.10),
    jockey(.298,.196,0,.040,.092),jockey(.343,.172,0,.012,.084)], 7, CAP);
  for (const side of [-1,1]) {
    loft([jockey(.095,.075,side*.105,.058,.054),jockey(.036,-.052,side*.17,.049,.047),
      jockey(.254,-.116,side*.112,.039,.037)], 5, SILK);
    loft([jockey(.226,-.110,side*.119,.035,.036),jockey(.306,-.119,side*.108,.028,.027)], 4, LEATHER);
    loft([jockey(-.305,-.018,side*.094,.094,.075),jockey(-.185,-.109,side*.17,.078,.066),
      jockey(-.044,-.225,side*.219,.061,.052)], 5, WHITE);
    loft([jockey(-.044,-.225,side*.22,.060,.052),jockey(-.159,-.319,side*.231,.052,.043),
      jockey(-.274,-.433,side*.222,.040,.039),jockey(-.171,-.447,side*.234,.029,.043)],5,LEATHER);
    // Short, taut reins follow the rider's hands and the lower jaw.
    loft([jockey(.29,-.119,side*.107,.011,.011),neck(.726,1.626,side*.122,.012,.012),
      neck(1.273,1.54,side*.093,.012,.012)],3,LEATHER);
  }
  return { xyz, indices, swatches };
}

// One texel holds model-space XYZ and a two-byte octahedral normal. Only the
// two adjacent gallop keys are read in a steady stride. The field shares the
// atlas, geometry and draw call, irrespective of its number of participants.
function bakeRunner() {
  const rest = makePose(0,0,0,true), geometry = new BufferGeometry();
  const vertices = rest.xyz.length / 3, height = 1 + 2*FRAMES;
  const pixels = new Float32Array(vertices * height * 4);
  geometry.setIndex(rest.indices);
  geometry.setAttribute('position',new Float32BufferAttribute(rest.xyz,3));
  geometry.setAttribute('swatch',new Float32BufferAttribute(rest.swatches,1));
  for (let row = 0; row < height; row++) {
    const coords = row === 0 ? rest.xyz : makePose(((row-1)%FRAMES)/FRAMES,1,row>FRAMES?1:0,false).xyz;
    geometry.attributes.position.array.set(coords);
    geometry.computeVertexNormals();
    const normals = geometry.attributes.normal.array;
    for (let i=0; i<vertices; i++) {
      const p=i*3, dst=(row*vertices+i)*4;
      const x=normals[p],y=normals[p+1],z=normals[p+2], inv=1/(Math.abs(x)+Math.abs(y)+Math.abs(z)||1);
      const nx = z>=0 ? x*inv : (1-Math.abs(y)*inv)*Math.sign(x || 1);
      const ny = z>=0 ? y*inv : (1-Math.abs(x)*inv)*Math.sign(y || 1);
      pixels[dst]=coords[p]; pixels[dst+1]=coords[p+1]; pixels[dst+2]=coords[p+2];
      pixels[dst+3]=Math.round((nx*.5+.5)*255)+256*Math.round((ny*.5+.5)*255);
    }
  }
  geometry.attributes.position.array.set(rest.xyz);
  geometry.deleteAttribute('normal');
  const atlas = new DataTexture(pixels,vertices,height,RGBAFormat,FloatType);
  atlas.minFilter=atlas.magFilter=NearestFilter; atlas.needsUpdate=true;
  return {geometry,atlas};
}

const vertexShader = `
  attribute float swatch;
  attribute vec3 racePose, horseCoat, horsePoints, jacket, helmet;
  uniform sampler2D poseAtlas;
  varying vec3 vColor, vNormal, vView;
  varying float vSheen;
  #include <fog_pars_vertex>
  vec3 unpackNormal(float n) {
    vec2 oct=vec2(mod(n,256.),floor(n/256.))/255.*2.-1.;
    vec3 v=vec3(oct,1.-abs(oct.x)-abs(oct.y));
    if(v.z<0.) v.xy=(1.-abs(v.yx))*sign(v.xy);
    return normalize(v);
  }
  void main() {
    float key=fract(racePose.x)*${FRAMES}.0;
    int i=int(floor(key)), j=(i+1)%${FRAMES};
    int drive=(racePose.z>.5)?${FRAMES}:0;
    vec4 a=texelFetch(poseAtlas,ivec2(gl_VertexID,1+drive+i),0);
    vec4 b=texelFetch(poseAtlas,ivec2(gl_VertexID,1+drive+j),0);
    vec3 p=mix(a.xyz,b.xyz,fract(key));
    vec3 n=mix(unpackNormal(a.w),unpackNormal(b.w),fract(key));
    float amp=smoothstep(.025,.68,racePose.y);
    if(amp<1.) {
      vec4 rest=texelFetch(poseAtlas,ivec2(gl_VertexID,0),0);
      p=mix(rest.xyz,p,amp);
      n=mix(unpackNormal(rest.w),n,amp);
    }
    vColor=swatch<.5?horseCoat:swatch<1.5?horsePoints:swatch<2.5?jacket:
      swatch<3.5?helmet:swatch<4.5?vec3(.074,.063,.054):swatch<5.5?vec3(.045,.031,.023):
      swatch<6.5?vec3(.79,.77,.71):swatch<7.5?vec3(.59,.34,.20):vec3(.009,.009,.008);
    if(swatch<.5) {
      float topline=smoothstep(.93,1.62,p.y);
      vColor*=mix(.79,1.08,topline);
    }
    vSheen=swatch<1.5?.12:swatch>4.5 && swatch<5.5?.07:.018;
    vNormal=normalize(mat3(instanceMatrix)*n);
    vec4 worldPosition=instanceMatrix*vec4(p,1.);
    vView=cameraPosition-worldPosition.xyz;
    vec4 mvPosition=modelViewMatrix*worldPosition;
    gl_Position=projectionMatrix*mvPosition;
    #include <fog_vertex>
  }`;

const fragmentShader = `
  varying vec3 vColor, vNormal, vView;
  varying float vSheen;
  #include <fog_pars_fragment>
  void main() {
    vec3 n=normalize(vNormal);
    vec3 sun=normalize(vec3(-.42,.75,.38));
    float key=max(0.,dot(n,sun));
    float lustre=pow(max(dot(n,normalize(normalize(vView)+sun)),0.),16.)*vSheen;
    float hemi=.68+.28*n.y;
    gl_FragColor=vec4(vColor*(hemi+key*.88)+vec3(1.,.89,.74)*lustre,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    #include <fog_fragment>
  }`;

export function createFieldLOD(scene,data,palette=[]) {
  const {geometry,atlas} = bakeRunner(), count=data.horses.length;
  const uniforms=UniformsUtils.clone(UniformsLib.fog);
  uniforms.poseAtlas={value:atlas};
  const material=new ShaderMaterial({vertexShader,fragmentShader,uniforms,fog:true});
  const mesh=new InstancedMesh(geometry,material,count);
  mesh.frustumCulled=false; mesh.instanceMatrix.setUsage(DynamicDrawUsage);
  const attr = name => {
    const buffer = new InstancedBufferAttribute(new Float32Array(count*3),3);
    geometry.setAttribute(name,buffer); return buffer;
  };
  const poses=attr('racePose').setUsage(DynamicDrawUsage);
  const coat=attr('horseCoat'), points=attr('horsePoints'), jacket=attr('jacket'), cap=attr('helmet');
  const color=new Color(), transform=new Object3D(), known=new Array(count);
  transform.rotation.order='YXZ'; transform.scale.setScalar(SCALE);
  function applyColors(i,spec) {
    const set=(attribute,value)=>{color.set(value);attribute.setXYZ(i,color.r,color.g,color.b);attribute.needsUpdate=true;};
    set(coat,spec.body || spec.Coat || '#98532d');
    set(points,spec.points || spec.ManeTail || '#2c211e');
    set(jacket,spec.silk || spec.Silks || '#38759c');
    set(cap,spec.cap || spec.Cap || '#f1c557');
    known[i]=spec;
  }
  for(let i=0;i<count;i++) applyColors(i,palette[i] || {});
  scene.add(mesh);
  return {
    update(i,position,yaw,lean,phaseCycles,speed01,drive01,colorSpec) {
      transform.position.copy(position); transform.position.y+=.38;
      transform.rotation.set(lean,yaw,0,'YXZ');
      transform.updateMatrix(); mesh.setMatrixAt(i,transform.matrix);
      poses.setXYZ(i,phaseCycles%1,speed01,drive01);
      if(colorSpec && known[i]!==colorSpec) applyColors(i,colorSpec);
    },
    finishFrame(){mesh.instanceMatrix.needsUpdate=true;poses.needsUpdate=true;},
    get visible(){return mesh.visible;},
    set visible(value){mesh.visible=value;},
    dispose(){scene.remove(mesh);mesh.dispose();geometry.dispose();material.dispose();atlas.dispose();}
  };
}
