import {
  BackSide,
  Matrix4,
  CanvasTexture,
  DataTexture,
  DoubleSide,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  RepeatWrapping,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
  type Texture,
} from 'three';
import { bridge, hump, rails, village, gravel } from '../../sim/road';

import { randomSource } from '../../sim/scenery';
import { cracks, stones, tarmac } from './tarmac';

// Estimated clear afternoon, 27 degrees elevation. Shading is in display RGB
// so the painted atlas, aerial perspective and sky use the same colour scale.
export const sunlight = new Vector3(-0.76, 0.51, 0.65).normalize();
export { randomSource };
const common = `
uniform sampler2D grain,panorama;
uniform vec3 sun,eye;
varying vec3 place;
float noiseAt(vec2 p){
  vec2 f=fract(p);
  return texture2D(grain,(floor(p)+f*f*(3.-2.*f)+.5)/256.).r;
}
vec3 air(vec3 ray){
  return mix(vec3(.82,.85,.86),vec3(1.,.89,.72),pow(max(0.,dot(ray,sun)),4.));
}
`;
export function lighting(phone: boolean, atlas: CanvasTexture, shadow: CanvasTexture) {
  const random = randomSource(511);
  const pixels = new Uint8Array(256 * 256 * 4);
  for (let i = 0; i < pixels.length; i++) pixels[i] = random() * 256;
  const grain = new DataTexture(pixels, 256, 256);
  grain.wrapS = grain.wrapT = RepeatWrapping;
  grain.magFilter = LinearFilter;
  grain.minFilter = LinearMipmapLinearFilter;
  grain.generateMipmaps = true;
  grain.needsUpdate = true;
  const aggregate = stones(phone, random);
  const crazed = cracks(phone, random);
  const uniforms = {
    aggregate: { value: aggregate },
    crazed: { value: crazed },
    panorama: { value: null as Texture | null },
    depthMap: { value: null as Texture | null },
    sunMatrix: { value: new Matrix4() },
    carMap: { value: null as Texture | null },
    carMatrix: { value: new Matrix4() },
    carFloor: { value: null as Texture | null },
    carPlane: { value: new Matrix4() },
    withCar: { value: false },
    portraits: { value: null as Texture | null },
    grain: { value: grain },
    sun: { value: sunlight },
    eye: { value: new Vector3() },
    time: { value: 0 },
    wake: { value: new Vector3() },
    atlas: { value: atlas },
    shade: { value: shadow },
  };
  const sky = new Mesh(
    new SphereGeometry(2600, 32, 16),
    new ShaderMaterial({
      uniforms,
      side: BackSide,
      depthWrite: false,
      vertexShader: `varying vec3 place;
    void main(){place=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader:
        common +
        `
    void main(){
      vec3 ray=normalize(place);
      vec3 color=texture2D(panorama,vec2(atan(ray.x,ray.z)/6.2831853,asin(max(0.,ray.y))*.63661977)).rgb;
      if(ray.y>.09){gl_FragColor=vec4(color,1.);return;}
      float ridge=noiseAt(ray.xz*6.)*.069+noiseAt(ray.xz*23.)*.012+noiseAt(ray.xz*110.)*.003;
      ridge*=smoothstep(1450.,2200.,eye.z);
      float trees=.004+.006*noiseAt(ray.xz*91.)+.003*noiseAt(ray.xz*570.);
      color=mix(vec3(.5,.53,.475)+.09*noiseAt((ray.xz+ray.y)*83.)+.038*noiseAt(ray.xz*324.),color,smoothstep(ridge,ridge+.002,ray.y));
      color=mix(vec3(.36,.395,.28)+.09*noiseAt(ray.xz*315.),color,smoothstep(trees,trees+.001,ray.y));
      if(ray.y<0.&&eye.y>-.15){
        float distanceToField=(-.15-eye.y)/ray.y;
        vec2 field=eye.xz+ray.xz*distanceToField;
        float parcel=noiseAt(floor(field*vec2(.007,.011)));
        vec3 crops=mix(vec3(.25,.34,.145),vec3(.72,.59,.32),smoothstep(.23,.68,parcel));
        if(parcel>.75)crops=vec3(.39,.30,.21);
        crops+=.11*(noiseAt(field*.09)-.5);
        crops+=.09*(noiseAt(field*1.4)-.5)+.04*sin(field.x*6.)*(1.-smoothstep(32.,100.,distanceToField));
        color=mix(crops,vec3(.58,.59,.49),1.-exp(-distanceToField*.0025));
      }
      gl_FragColor=vec4(color,1.);
    }`,
    }),
  );
  sky.renderOrder = 100;
  const material = new ShaderMaterial({
    uniforms,
    defines: phone ? { PHONE: 1 } : {},
    side: DoubleSide,
    alphaToCoverage: true,
    vertexShader: `
    uniform float time; uniform vec3 eye,wake;
    varying float fade;
    attribute vec3 tint;
    attribute vec3 detail;
    varying vec2 coords;
    varying vec3 place,paint,info;
    void main(){
      place=position;
      fade=0.;
      #ifdef USE_INSTANCING
      fade=instanceMatrix[0].w;
      place=(instanceMatrix*vec4(position,1.)).xyz;
      #endif
      if(detail.z==8.){
        place.x+=position.y*position.y*.31*sin(place.z*2.+time*2.);
        place.y-=position.y*smoothstep(24.,35.,distance(place,eye));
      }
      if(detail.z==2.||detail.z==8.){
        vec2 away=place.xz-wake.xy;
        float bend=(1.-smoothstep(1.,4.9,length(away)))*min(1.,wake.z*.055);
        float tip=detail.z==8.?position.y:max(0.,.25-uv.y);
        place.xz+=away*.28*tip*bend;
        place.y-=tip*.69*bend;
      }
      if(detail.z==3.) place.x+=.045*sin(place.z*1.7+time*1.65+place.y);
      if(detail.z==2.) place.x+=.061*(.25-uv.y)*sin(position.z*1.7+time*2.1);
      coords=uv;paint=tint; info=detail;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(place,1.);
    }`,
    fragmentShader:
      common +
      `
    varying vec3 paint,info;
    varying float fade;
    varying vec2 coords;
    uniform sampler2D atlas,shade,portraits,aggregate,crazed;
    uniform bool withCar;
    uniform highp sampler2DShadow depthMap;
    uniform highp sampler2D carMap;
    uniform sampler2D carFloor;
    uniform mat4 sunMatrix,carMatrix,carPlane;
    // Which share of the sun the car lets past. Its shadow gets softer the farther the ground lies behind it.
    float pastCar(vec3 point){
      vec3 at=(carMatrix*vec4(point,1.)).xyz;
      if(any(greaterThan(abs(at-.5),vec3(.5))))return 1.;
      vec2 texel=at.xy*vec2(textureSize(carMap,0))-.5;
      ivec2 base=ivec2(floor(texel));
      vec2 share=fract(texel);
      float open=0.;
      for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){
        vec2 weight=clamp(vec2(1.5)-abs(vec2(x,y)-share),0.,1.);
        open+=weight.x*weight.y*step(at.z-.0014,texelFetch(carMap,base+ivec2(x,y),0).r);
      }
      return open/4.;
    }
    // And of the sky, on the ground under it.
    float underCar(vec3 point){
      vec3 at=(carPlane*vec4(point,1.)).xyz;
      vec2 spot=vec2(at.x,-at.z)/14.+.5;
      float far=length(spot-.5)*2.;
      return mix(texture2D(carFloor,spot).r,1.,smoothstep(.5,.95,far));
    }
    float visibility(vec3 point){
      vec3 location=(sunMatrix*vec4(point,1.)).xyz;
      location.z-=.00083;
      #ifdef PHONE
      return texture(depthMap,location);
      #else
      vec2 shift=vec2(.63/${phone ? 1024 : 2048}.,0.);
      return .25*(texture(depthMap,location+shift.xyy)+texture(depthMap,location-shift.xyy)+
        texture(depthMap,location+shift.yxy)+texture(depthMap,location-shift.yxy));
      #endif
    }
    float line(float d,float width){
      float blur=max(.001,fwidth(d)*.55);
      return 1.-smoothstep(width-blur,width+blur,abs(d));
    }
    ${tarmac(phone)}
    void main(){
      vec3 ray=normalize(place-eye);
      float depth=distance(place,eye);
      if(fade!=0.){
        float threshold=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
        if(threshold>fade) discard;
      }
      float station=info.x,left=info.y,side=abs(left);
      // The bump is how much more or less sun a spot gets than level ground.
      float baked=1.,bump=1.;vec3 color=paint;float coverage=1.;
      if(info.z>6.5&&info.z<7.5){
        vec4 tree=texture2D(portraits,coords);
        if(tree.a<.12)discard;
        gl_FragColor=vec4(mix(tree.rgb/max(.32,tree.a),air(ray),1.-exp(-depth*.00089)),smoothstep(.12,.52,tree.a));
        return;
      }
      if(info.z>7.5&&info.z<8.5){
        float light=texture(depthMap,(sunMatrix*vec4(place,1.)).xyz-vec3(0.,0.,.001));
        gl_FragColor=vec4(paint*mix(vec3(.39,.475,.61),vec3(1.08,1.025,.94),light),1.);
        return;
      }
      if(info.z>2.5&&info.z<3.5){
        vec4 leaf=texture2D(atlas,coords);
        if(leaf.a<.14)discard;
        #ifdef PHONE
        float light=1.;
        
        color*=leaf.rgb*.95;
        #else
        float light=depth<39.?mix(visibility(place),1.,smoothstep(28.,39.,depth)):1.;
        color*=leaf.rgb*(.65+.33*noiseAt(place.xz*.32)+.19*pow(max(0.,dot(ray,sun)),3.));
        #endif
        color*=mix(vec3(.59,.625,.69),vec3(1.08,1.025,.94),light);
        gl_FragColor=vec4(mix(color,air(ray),1.-exp(-depth*.00089)),smoothstep(.14,.61,leaf.a));
        return;
      }
      vec2 ground=place.xz+place.y*vec2(.61,.87);
      float broad=noiseAt(ground*.32);
      float mottling=noiseAt(ground*2.7);
      vec3 grit=texture2D(grain,ground*.41).rgb-.5;
      if(info.z<.5){
        float edge=side+(mottling-.5)*.14+(broad-.5)*.17+.05*(noiseAt(ground*11.)-.5)+.018*(noiseAt(ground*41.)-.5);
        bool village=station>=${village[0]}.&&station<${village[1]}.;
        bool ripio=station>=${gravel[0]}.&&station<${gravel[1]}.;
        bool span=station>=${bridge[0]}.&&station<=${bridge[1]}.;
        float tracks=abs(abs(side-1.825)-.71);
        float wear=smoothstep(.04,.46,tracks+.056*(broad-.5));
        float grainSize=texture2D(grain,ground*.168).b-.5;
        float speck=.034*grainSize+grit.r*.106+grit.g*.075+(mottling-.5)*.031;
        if(village){
          bool pavement=side>4.;
          vec2 block=vec2(left,station)/(pavement?vec2(.32):vec2(.29,.17));
          float close=1.-smoothstep(9.,29.,depth);
          if(!pavement){
            block.y+=.17*noiseAt(ground*1.2)+.06*mottling;
            block.x+=noiseAt(vec2(floor(block.y),.4))*3.+.12*broad+.11*grit.r;
          }
          vec2 local=fract(block)-.5;
          vec2 joint=abs(local);
          float stone=noiseAt(floor(block));
          float rim=pavement?max(joint.x,joint.y):length(max(joint-.28,0.))+.28;
          float roundness=smoothstep(.31,.51,rim);
          color=(pavement?vec3(.64,.55,.46):vec3(.52,.506,.485))+.18*(stone-.5)+speck*1.45;
          color+=close*(roundness*(.16*local.x-.19*local.y)-.21*smoothstep(.43,.51,rim+.044*grit.x));
          color+=.072*(1.-wear)*(1.-roundness*close)+.068*(broad-.5);
          if(abs(station-${hump}.)<1.75) color=mix(color,vec3(.91,.69,.23),step(.4,fract(left+abs(station-${hump}.)*.45))*mottling);
        }else if(edge<3.65&&!ripio || span && side<5.){
          color=span?vec3(.64,.62,.57):vec3(.425,.422,.414);
          vec2 road=vec2(left,station);
          float tar=0.;
          vec4 chips=stonesAt(place.xz,mottling);
          #ifndef PHONE
          color+=.021*(noiseAt(road*vec2(7.,.08))-.5);
          float fault=left+2.31+.27*(noiseAt(road*.31)-.5)+.066*(mottling-.5);
          tar=line(fault,.013)*smoothstep(.51,.68,noiseAt(road*.061));
          color-=.18*tar;
          float drip=noiseAt(road*vec2(4.,1.53))+.26*mottling;
          float oil=smoothstep(.78,.96,drip)*(1.-smoothstep(.08,.44,abs(side-1.825)));
          color-=vec3(.059,.065,.069)*oil;
          color-=.052*smoothstep(3.34,3.68,side)*smoothstep(.19,.34,abs(grit.g));
          float edgeCrack=abs(noiseAt(road*5.7)+.12*grit.g-.48);
          color-=.13*line(edgeCrack,.028)*smoothstep(2.99,3.62,side)*(1.-smoothstep(4.,14.,depth));
          if(station>1930.&&station<3020.)color-=.046*(1.-smoothstep(.03,.25,tracks))*smoothstep(.39,.76,noiseAt(road*.033));
          #endif
          color+=.031*(mottling-.5)+.056*wear+.023*(broad-.5)-.024*(1.-smoothstep(.02,.27,abs(side-1.825)));
          if(!span)age(road,place.xz,tracks,depth,color,chips,tar);
          repair(road,broad,color,chips,tar);
          pothole(place,ray,station,color,chips,bump);
          color*=1.+.95*(chips.r-.5);
          // The wheels have ground the stones flat in their tracks.
          vec2 rise=(chips.gb-.5)*(.34+.3*wear);
          bump*=max(.2,1.-dot(rise,sun.xz)/sun.y);
          #ifndef PHONE
          float seam=left-.46-.045*noiseAt(ground*.56)-.008*mottling;
          color-=.14*line(seam,.012)*smoothstep(.36,.63,noiseAt(ground*.026));
          #endif
          float shine=pow(max(0.,dot(reflect(ray,normalize(vec3(-.5*rise.x,1.,-.5*rise.y))),sun)),16.);
          color+=vec3(.24,.195,.14)*shine*(.63+.3*mottling+.32*(1.-wear)+tar)+vec3(.074,.083,.099)*pow(1.-abs(ray.y),6.);
          bool yellow=station>1860.&&station<3070.||station>4920.||station<65.;
          float stripe=line(side-3.46,.068);
          if(yellow) stripe=max(stripe,line(side-.12,.055));
          else if(mod(station,12.)<4.5) stripe=max(stripe,line(left,.065));
          // The paint has gone from the hollows between the stones first, then from the stones.
          float painted=.93*smoothstep(.0,.3,chips.a+.75*noiseAt(road*2.9)+.45*noiseAt(road*17.)-.42);
          color=mix(color,yellow&&side<1.?vec3(.95,.71,.22):vec3(.93,.91,.83),stripe*painted);
          ${[...bridge, ...rails].map((station) => `color=mix(color,vec3(.17,.15,.13),line(station-${station.toFixed(3)},.075));`).join('\n')}
        }else{
          vec3 soil=vec3(.655,.555,.44)+.11*(broad-.5)+.07*(mottling-.5);
          if(ripio) soil+=.11*wear+.07*(noiseAt(ground*.7)-.5)+.021*cos(station*8.976+left*.4)*(1.-smoothstep(12.,50.,depth));
          else soil-=.05*(1.-smoothstep(.02,.3,abs(abs(side-4.76)-.62+.11*(noiseAt(ground*vec2(.9))-.5))))*(.55+.7*mottling);
          // Earth with gravel in it, more of it where the tarmac crumbles away
          vec4 gravel=stonesAt(place.xz*.6,mottling);
          float loose=smoothstep(.42,.6,gravel.a*(.55+.45*noiseAt(ground*1.3))+(ripio?.2*wear:.24*(1.-smoothstep(3.7,4.3,side))));
          soil=mix(soil+.5*(gravel.r-.5)*.12,vec3(.6,.555,.5)*(1.+1.2*(gravel.r-.5)),.8*loose);
          vec2 rise=(gravel.gb-.5)*(.16+.6*loose)+.35*(vec2(noiseAt(ground*7.+3.),noiseAt(ground*7.+91.))-.5)*(1.-smoothstep(5.,22.,depth));
          bump=max(.25,1.-dot(rise,sun.xz)/sun.y);
          // The tarmac stands a little higher.
          soil*=1.-.42*(1.-smoothstep(3.65,3.7,edge));
          float grass=smoothstep(4.8,5.75,edge+.46*broad+.25*mottling);
          vec3 pasture=mix(vec3(.3,.34,.155),vec3(.78,.68,.365),.5*broad+.3*mottling+.2*noiseAt(ground*.044));
          #ifndef PHONE
          pasture+=.23*(noiseAt(ground*16.)-.5)+.14*(noiseAt(ground*5.)-.5);
          #endif
          color=mix(soil,pasture+speck,grass);
          bump=mix(bump,1.,grass);
        }
        vec2 tile=vec2(mod(floor(station/100.),8.),floor(station/800.));
        vec2 local=vec2(left/32.+.5,fract(station/100.));
        if(side<15.9)baked=texture2D(shade,(tile+local)/8.).r;
      }else if(info.z>8.5){
        color=texture2D(atlas,coords).rgb*(.94+.11*mottling);
      }else if(info.z>4.5){
        float bark=noiseAt(vec2(place.x+place.z,place.y*.36)*8.)+.26*mottling+.13*grit.r;
        color*=.67+.48*smoothstep(.39,.44,bark)+.23*smoothstep(.71,.74,bark);
        if(info.z<5.5 && place.y<1.29+.08*mottling)color=vec3(.84,.82,.74)+.13*(bark-.5);
      }else if(info.z>3.5){
        vec2 rock=vec2(station+.32*left,place.y*2.7+.18*station+.41*noiseAt(ground*.2));
        float strata=noiseAt(rock*1.7)+.36*noiseAt(rock*5.);
        float bedding=fract(rock.y*.51+.36*broad+.14*mottling);
        float fissure=abs(noiseAt(rock*vec2(1.3,.19))-.5);
        color*=.61+.41*strata+.34*grit.r-.25*smoothstep(.73,.98,bedding)-.29*(1.-smoothstep(.0,.039,fissure));
      }else if(info.z>1.5){
        vec4 leaf=texture2D(atlas,coords);
        coverage=smoothstep(.14,.68,leaf.a);
        if(coverage<.01) discard;
        color*=.7+.4*mottling;
        color*=leaf.rgb;
      }else{
        if(info.z>1.1){
          float scratch=noiseAt(vec2(station*.85,place.y*163.));
          color-=vec3(.22,.26,.28)*smoothstep(.73,.86,scratch)*smoothstep(.57,.82,mottling);
          color+=.055*(noiseAt(place.xy*91.)-.5);
        }
        if(info.z<1.1){
          color*=.76+.24*smoothstep(-.2,1.,place.y);
          if(station>3549.&&station<3601.){
            float stain=noiseAt(vec2(station*5.,place.y*.78))+.29*mottling;
            color*=.77+.23*smoothstep(.08,.83,place.y-.28*stain);
            color-=vec3(.11,.107,.085)*smoothstep(.72,1.,stain);
          }
          if(station>=4000.&&station<=4300.){
            float stain=noiseAt(vec2(station*4.,place.y*1.2));
            color*=.81+.19*smoothstep(.16,1.26,place.y-.51*stain);
            color-=.14*smoothstep(.66,.82,mottling*.4+stain*.6);
          }
          if(station>750.&&station<795.&&left>21.)
            color*=.89+.11*cos(place.y*38.)*(1.-smoothstep(.04,.14,fwidth(place.y)));
        }
        color+=.086*(mottling-.5)+.08*grit.r+.12*(broad-.5);
      }
      {
        float light=baked;
        if(depth<39.)light=mix(visibility(place),baked,smoothstep(28.,39.,depth));
        light*=bump;

        if(info.z==0.&&station>=4000.&&station<4300.){
          float trunk=length(vec2(mod(station-3.5,12.5)-6.25,side-4.86));
          color*=.56+.44*smoothstep(.23,.93,trunk);
          color*=1.-.18*exp(-abs(side-4.)*12.);
        }
        float sky=1.;
        if(withCar&&info.z<.5&&depth<90.){
          light*=pastCar(place);
          sky=underCar(place);
        }
        color*=mix(vec3(.39,.475,.61)*(.1+.9*sky),vec3(1.08,1.025,.94)*(.55+.45*sky),light);
      }
      if(coverage<.01)discard;

      gl_FragColor=vec4(mix(color,air(ray),1.-exp(-depth*.00135)),coverage);
    }`,
  });
  return { sky, material, grain, aggregate, crazed, uniforms };
}
