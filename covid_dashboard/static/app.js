const $ = id => document.getElementById(id);
const fmt = value => value === null || value === undefined ? "Not reported" : Math.round(value).toLocaleString("en-US");
const config = {responsive:true,displayModeBar:false,topojsonURL:"/static/topojson/"};
let meta, geo, mode = "cumulative", mapRevision = 0, seriesRevision = 0;
let mapRows = [], mapBound = false;
const colors = [[0,"#fff3b0"],[.25,"#fbc568"],[.5,"#f58b32"],[.75,"#d54335"],[1,"#8e132a"]];
function status(text, error=false) { $("status").textContent=text; $("status").classList.toggle("error",error); }
async function api(path, params={}) {
 const response = await fetch(path+"?"+new URLSearchParams(params));
 const body = await response.json();
 if (!response.ok) throw new Error(body.error || "Could not load the archive.");
 return body;
}
function run(action) { action().catch(error => status(error.message,true)); }
function populateCounties(preferred) {
 const state = $("state").value;
 const counties = meta.counties.filter(row => !state || row.state===state);
 $("county").replaceChildren(...counties.map(row=>new Option(row.name+" · "+row.state,row.id)));
 if (counties.some(row=>row.id===preferred)) $("county").value=preferred;
 else if (counties.some(row=>row.id==="09009")) $("county").value="09009";
}
function seriesParams() {
 return {id:$("county").value,metric:$("metric").value,mode,start:$("start").value,end:$("end").value};
}
function validRange() {
 if ($("start").value > $("end").value) throw new Error("Choose a start date on or before the end date.");
}
async function drawMap() {
 const revision = ++mapRevision;
 status("Updating the county map…");
 const metric = $("metric").value, logarithmic = $("scale").value==="log";
 const result = await api("/api/map",{date:$("snapshot").value,state:$("state").value,metric});
 if (revision!==mapRevision) return;
 mapRows=result.rows;
 $("map-title").textContent="Cumulative reported "+metric;
 $("map-date").textContent="Snapshot · "+result.date;
 $("coverage").textContent=result.unmapped+" unmatched areas available in selector";
 const values=result.rows.map(row=>row[metric]);
 const maximum=Math.max(1,...values.filter(x=>x!==null));
 const ticks=[0,1,10,100,1000,10000,100000,1000000,10000000].filter(x=>x<=maximum);
 const trace={
  type:"choropleth",geojson:geo,locations:result.rows.map(row=>row.id),featureidkey:"id",
  z:values.map(value=>value===null?null:logarithmic?Math.log10(1+value):value),
  customdata:result.rows.map(row=>[row.name,row.state,fmt(row.cases),fmt(row.deaths),
   row.pre_report?"Before first report":row.reported,row[metric]===null?"Not reported":fmt(row[metric])]),
  colorscale:colors,zmin:0,zmax:logarithmic?Math.log10(1+maximum):maximum,
  marker:{line:{color:"#ffffff",width:.25}},colorbar:{thickness:9,len:.68,x:1,
    title:{text:metric,font:{size:10}},tickfont:{size:9,color:"#806b61"},
    ...(logarithmic?{tickvals:ticks.map(x=>Math.log10(1+x)),ticktext:ticks.map(x=>x>=1000000?x/1000000+"m":x>=1000?x/1000+"k":String(x))}:{tickformat:"~s"})},
  hovertemplate:"<b>%{customdata[0]}, %{customdata[1]}</b><br>Cases: %{customdata[2]}<br>Deaths: %{customdata[3]}<br>Last report: %{customdata[4]}<extra></extra>"
 };
 const state=$("state").value;
 await Plotly.react("map",[trace],{
   margin:{l:5,r:25,t:10,b:0},paper_bgcolor:"#ffffff",
   geo:{scope:state==="Puerto Rico"?"world":"usa",projection:{type:state==="Puerto Rico"?"mercator":"albers usa"},showlakes:false,bgcolor:"#ffffff",
     showland:true,landcolor:"#fcf0e3",showcoastlines:false,showframe:false,
     ...(state&&result.rows.length?{fitbounds:"locations"}:{})},
   font:{family:"DM Sans, sans-serif",color:"#38251f"},uirevision:state
 },config);
 if (revision!==mapRevision) return;
 if (!mapBound) {
   $("map").on("plotly_click", event=>{
     const id=event.points[0].location;
     if (!meta.counties.some(row=>row.id===id)) return;
     $("county").value=id;
     run(drawSeries);
   });
   mapBound=true;
 }
 const ranking=$("ranking");
 ranking.replaceChildren();
 const top=result.ranking[0]?.[metric]||1;
 result.ranking.forEach(row=>{
   const button=document.createElement("button");button.className="rank-row";
   const title=document.createElement("div");title.className="rank-title";
   const name=document.createElement("span");name.textContent=row.name;
   const count=document.createElement("strong");count.textContent=fmt(row[metric]);
   title.append(name,count);
   const state=document.createElement("small");state.textContent=row.state;
   const bar=document.createElement("div");bar.className="bar";
   const fill=document.createElement("i");fill.style.width=Math.max(1,row[metric]/top*100)+"%";bar.append(fill);
   button.append(title,state,bar);button.addEventListener("click",()=>{$("county").value=row.id;run(drawSeries);});
   ranking.append(button);
 });
 status("Archive loaded · "+meta.min_date+" to "+meta.max_date+" · Click a county to explore");
}
async function drawSeries() {
 validRange();
 const revision=++seriesRevision, params=seriesParams();
 const data=await api("/api/series",params);
 if(revision!==seriesRevision)return;
 const metric=params.metric, county=data.county, daily=mode==="daily";
 $("selection-title").textContent=county.name+", "+county.state;
 $("series-subtitle").textContent=daily?"Daily reported "+metric+" · trailing 7-day mean · corrections retained":"Cumulative reported "+metric+" · separate county and state scales";
 $("county-stat-label").textContent="AREA "+metric.toUpperCase()+" · CUMULATIVE";
 $("state-stat-label").textContent="STATE "+metric.toUpperCase()+" · CUMULATIVE";
 const a=data.county_snapshot[metric],b=data.state_snapshot[metric];
 $("county-stat").textContent=fmt(a);$("state-stat").textContent=fmt(b);
 $("county-asof").textContent=data.county_snapshot.reported?"Last report · "+data.county_snapshot.reported:"Before first report";
 $("state-asof").textContent=data.state_snapshot.reported?"Last report · "+data.state_snapshot.reported:"Before first report";
 $("share-stat").textContent=a!==null&&b>0?(a/b*100).toFixed(2)+"%":"—";
 $("download").href="/api/download?"+new URLSearchParams(params);
 const ytitle=daily?"7-day mean of daily "+metric:"Cumulative "+metric;
 const traces=[
  {type:"scatter",mode:"lines",x:data.local.dates,y:data.local.values,name:county.name+" · left",
   line:{color:"#b82d35",width:2.5},fill:daily?"tozeroy":"none",fillcolor:"rgba(184,45,53,0.07)",connectgaps:false,
   hovertemplate:"%{x}<br>"+county.name+": %{y:,.1f}<extra></extra>"},
  {type:"scatter",mode:"lines",x:data.state.dates,y:data.state.values,name:county.state+" · right",
   yaxis:"y2",line:{color:"#e98120",width:2,dash:"dot"},connectgaps:false,
   hovertemplate:"%{x}<br>"+county.state+": %{y:,.1f}<extra></extra>"}
 ];
 await Plotly.react("trend",traces,{
   margin:{l:70,r:75,t:42,b:42},paper_bgcolor:"#ffffff",plot_bgcolor:"#ffffff",
   font:{family:"DM Sans, sans-serif",size:10,color:"#806b61"},hovermode:"x unified",
   legend:{orientation:"h",x:0,y:1.19,font:{size:10}},
   xaxis:{type:"date",showgrid:false,zeroline:false,tickformat:"%b %Y",title:{text:"Reporting date",font:{size:10}}},
   yaxis:{title:{text:"County / area · "+ytitle,font:{color:"#b82d35",size:10}},
          tickfont:{color:"#b82d35"},gridcolor:"#f4e6d9",rangemode:"tozero",zerolinecolor:"#e0cbb8"},
   yaxis2:{title:{text:county.state+" · "+ytitle,font:{color:"#b9630d",size:10}},
           overlaying:"y",side:"right",showgrid:false,tickfont:{color:"#b9630d"},rangemode:"tozero",zeroline:false},
 },config);
 $("trend-note").textContent="County / area uses the red left axis. State uses the orange right axis. Axes are scaled independently; line crossings do not imply equal counts. "+
 (daily?"Daily differences retain negative corrections. The mean requires seven consecutive non-missing daily changes.":"Values follow the source reporting calendar; missing observations remain gaps.")+
 (!county.mapped?" This reporting area has no matching map boundary.":"");
}
function setupCountySearch() {
 const input = $("county-search"), list = $("county-results");
 let matches = [], activeIndex = -1;

 function close() {
   list.hidden = true;
   input.setAttribute("aria-expanded", "false");
   input.removeAttribute("aria-activedescendant");
   activeIndex = -1;
 }

 function choose(county) {
   input.value = county.name + " · " + county.state;
   close();
   $("state").value = county.state;
   populateCounties(county.id);
   $("search-status").textContent = "Selected " + input.value;
   run(async () => { await Promise.all([drawMap(), drawSeries()]); });
 }

 function highlight(index) {
   activeIndex = index;
   const options = [...list.querySelectorAll('[role="option"]')];
   options.forEach((option, i) => option.setAttribute("aria-selected", String(i === index)));
   if (options[index]) {
     input.setAttribute("aria-activedescendant", options[index].id);
     options[index].scrollIntoView({block: "nearest"});
   }
 }

 input.addEventListener("input", () => {
   const query = input.value.trim().toLocaleLowerCase();
   list.replaceChildren();
   activeIndex = -1;
   input.removeAttribute("aria-activedescendant");
   if (!query) { close(); return; }
   const words = query.split(/\s+/);
   matches = meta.counties.filter(county => {
     const text = (county.name + " " + county.state).toLocaleLowerCase();
     return words.every(word => text.includes(word));
   }).slice(0, 12);
   for (const [index, county] of matches.entries()) {
     const option = document.createElement("div");
     option.id = "county-match-" + index;
     option.className = "search-result";
     option.setAttribute("role", "option");
     option.setAttribute("aria-selected", "false");
     const name = document.createElement("span");
     name.textContent = county.name;
     const state = document.createElement("small");
     state.textContent = county.state;
     option.append(name, state);
     option.addEventListener("click", () => choose(county));
     list.append(option);
   }
   if (!matches.length) {
     const empty = document.createElement("div");
     empty.className = "search-empty";
     empty.textContent = "No matching counties. Try a county or state name.";
     list.append(empty);
   }
   list.hidden = false;
   input.setAttribute("aria-expanded", "true");
   $("search-status").textContent = matches.length
     ? matches.length + " suggestions. Use arrow keys and Enter to select."
     : "No matching counties.";
 });

 input.addEventListener("keydown", event => {
   if (event.key === "Escape") { close(); return; }
   if (list.hidden || !matches.length) return;
   if (event.key === "ArrowDown" || event.key === "ArrowUp") {
     event.preventDefault();
     const step = event.key === "ArrowDown" ? 1 : -1;
     highlight((activeIndex + step + matches.length) % matches.length);
   } else if (event.key === "Enter") {
     event.preventDefault();
     choose(matches[activeIndex < 0 ? 0 : activeIndex]);
   }
 });
 input.addEventListener("blur", close);
 // Keep input focus until a result's click handler has selected it.
 list.addEventListener("mousedown", event => event.preventDefault());
}

async function init(){
 [meta,geo]=await Promise.all([api("/api/meta"),api("/api/geojson")]);
 ["snapshot","start","end"].forEach(id=>{$(id).min=meta.min_date;$(id).max=meta.max_date;});
 $("snapshot").value=meta.max_date;$("start").value=meta.min_date;$("end").value=meta.max_date;
 meta.states.forEach(state=>$("state").add(new Option(state,state)));
 populateCounties("09009");
 setupCountySearch();
 $("metric").addEventListener("change",()=>run(async()=>{await Promise.all([drawMap(),drawSeries()]);}));
 ["snapshot","scale"].forEach(id=>$(id).addEventListener("change",()=>run(drawMap)));
 $("state").addEventListener("change",()=>{populateCounties($("county").value);run(async()=>{await Promise.all([drawMap(),drawSeries()]);});});
 $("county").addEventListener("change",()=>run(drawSeries));
 ["start","end"].forEach(id=>$(id).addEventListener("change",()=>run(drawSeries)));
 ["daily","cumulative"].forEach(id=>$(id).addEventListener("click",()=>{
   mode=id;["daily","cumulative"].forEach(key=>$(key).classList.toggle("active",key===mode));run(drawSeries);
 }));
 $("reset").addEventListener("click",()=>{
   $("county-search").value="";$("county-results").hidden=true;
   $("county-search").setAttribute("aria-expanded","false");
   $("metric").value="cases";$("state").value="";$("scale").value="log";
   $("snapshot").value=meta.max_date;$("start").value=meta.min_date;$("end").value=meta.max_date;
   mode="cumulative";$("cumulative").classList.add("active");$("daily").classList.remove("active");
   populateCounties("09009");run(async()=>{await Promise.all([drawMap(),drawSeries()]);});
 });
 await Promise.all([drawMap(),drawSeries()]);
}
run(init);
