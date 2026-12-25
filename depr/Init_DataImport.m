function Init_DataImport(path_load,path_save,step,setup)

%% Import data from excel sheet and converting them into matlab data
    name=dir([path_load 'B_00_' setup.bak '*.xlsx']); %Only B_00_ is needed to identify excel sheet
    %parameter location:
    [LOC,~,~] = xlsread(fullfile(path_load,name.name),'Geographie');
    loc.deg_lon=LOC(1);
    loc.deg_lat=LOC(2);
    loc.degN_wall=LOC(3);
    loc.degN_roof=LOC(4); 
    loc.plz=LOC(5);
    
    %parameter geometrie:
    [GEO,~,~] = xlsread(fullfile(path_load,name.name),'Geometrie');
    geo.h_storey=GEO(1);
    geo.h_room=GEO(2);
    geo.rel_frame=GEO(3);
    geo.deg_roof=GEO(4);
    geo.C_build=GEO(5);
    geo.U_WBF=GEO(6:7);
    geo.U_ceilCor=GEO(8);
    geo.U_floorCor=GEO(9);
   
    %parameter radiator:
    [RAD,~,~] = xlsread(fullfile(path_load,name.name),'Radiator');
    rad.dT_nom = RAD(1);
    rad.Qflow_nom = RAD(2);
    rad.exp_rad = RAD(3);
    rad.T_sup_nom = RAD(4);
    rad.T_ret_nom = RAD(5);
    rad.T_air_nom = RAD(6);
    rad.dT_shift_hcurve = RAD(7);
    rad.oversize = RAD(8);
    
    %parameter radiator:
    [EXC,~,~] = xlsread(fullfile(path_load,name.name),'Heizkoerpertausch');
    exc.dT_nom = EXC(1);
    exc.Qflow_nom = EXC(2);
    exc.exp_rad = EXC(3);
    exc.T_sup_nom = EXC(4);
    exc.T_ret_nom = EXC(5);
    exc.T_air_nom = EXC(6);

    %parameter actual status: [Fns | Wnd | Dch | Bdn]
    [ACT,~,~] = xlsread(fullfile(path_load,name.name),'Ist-Stand');
    comp.rel_mro=ACT(1,1:8); %comp.rel_mro(isnan(comp.rel_mro)) = [];
    comp.t_span=ACT(2,1:8); %comp.t_span(isnan(comp.t_span)) = [];
    init.t_start=ACT(3,1:8); %init.t_start(isnan(init.t_start)) = [];
    init.input=ACT(4,1:8);
    comp.probe.rel_mro=ACT(1,9);
    comp.probe.t_span=ACT(2,9);
    
    %parameter original status: [Fns | Wnd | Dch | Bdn]
    [ORG,~,~] = xlsread(fullfile(path_load,name.name),'Erbauung');
    init.input_org=ORG(1,:);

    %parameter space heating:
    [SH,~,~] = xlsread(fullfile(path_load,name.name),'RW');
    sh.T_cool_set=SH(1);
    sh.T_heat_set=SH(2);
    sh.Qflow_heat_max=SH(3);
    sh.Qflow_cool_max=SH(4);
    sh.eta_hru=SH(5);
    sh.rel_aer=SH(6);
    sh.T_heat_lim=SH(7);
    sh.V_storage=SH(8);
    sh.U_storage=SH(9);
    sh.T_amb_base=SH(10);
    sh.dT_storage_loss=SH(11);
    sh.pipe_storage_loss=SH(12);

    %parameter domestic hot water:
    [DHW,~,~] = xlsread(fullfile(path_load,name.name),'TWW');
    dhw.T_sup_set=DHW(1);
    dhw.T_cold=DHW(2);
    dhw.dT_hx=DHW(3);
    dhw.UA_hx=DHW(4);
    dhw.dT_circ=DHW(5);
    dhw.UA_circ=DHW(6);
    dhw.V_storage=DHW(7);
    dhw.U_storage=DHW(8);
    dhw.lambda_storage=DHW(9);
    dhw.T_amb_base=DHW(10);
    dhw.hyst_low = DHW(11);
    dhw.hyst_high = DHW(12);
    dhw.circ_start = DHW(13);
    dhw.circ_end = DHW(14);
    dhw.n_node = DHW(15);
    
    if strcmp(setup.mfh,'KMH')
        dhw.V_storage = 0.4; %m³
    elseif strcmp(setup.mfh,'MMH')
        dhw.V_storage = 0.9; %m³
    elseif strcmp(setup.mfh,'GMH')
        dhw.V_storage = 2.0; %m³
    end

    %parameter shading:
    [SHA,~,~] = xlsread(fullfile(path_load,name.name),'Verschattung');
    shad.rel=SHA(1);
    shad.set=SHA(2);
    shad.hys=SHA(3);
    shad.albedo=SHA(4);

    %saving the parameters to folder
    save(fullfile(path_save, sprintf('location.mat')),'loc');
    save(fullfile(path_save, sprintf('geometrie.mat')),'geo');
    save(fullfile(path_save, sprintf('radiator.mat')),'rad');
    save(fullfile(path_save, sprintf('exchange.mat')),'exc');
    save(fullfile(path_save, sprintf('component.mat')),'comp'); 
    save(fullfile(path_save, sprintf('initial.mat')),'init');
    save(fullfile(path_save, sprintf('sh.mat')),'sh');
    save(fullfile(path_save, sprintf('dhw.mat')),'dhw');
    save(fullfile(path_save, sprintf('shading.mat')),'shad');
    
    %--------------------------------------------------------------------------
    %weather file - 1 hour resolution --> structure: GlobHorIrrad | DirNormIrrad | DiffHorIrrad | DryBulbTemp
    name=dir([path_load 'B_10_*.xlsx']); 
    [weather_file,~,~] = xlsread(fullfile(path_load,name.name),'Data');
%     save(fullfile(path_save, sprintf('weather_raw.mat')),'weather_file');

    %--------------------------------------------------------------------------
    %building occupation file - 7 day weak repetition 
    name=dir([path_load 'B_20_*.xlsx']); 
    [occupation_file,~,~] = xlsread(fullfile(path_load,name.name));
%     save(fullfile(path_save, sprintf('occup_raw.mat')),'occupation_file');

    %--------------------------------------------------------------------------
    %construction price index
    name=dir([path_load 'B_30_*.xlsx']); 
    [building_price,~,~] = xlsread(fullfile(path_load,name.name),'Baupreisindex');
    save(fullfile(path_save, sprintf('building_price.mat')),'building_price');

    %--------------------------------------------------------------------------
    %parameter heatload
    name=dir([path_load 'B_60_*.xlsx']); 
    [TNOM,~,~] = xlsread(fullfile(path_load,name.name));
    [idx,~]=find(TNOM(:,2)==loc.plz); % find standard ambient temperature
    heatload.T_amb_nom_max = TNOM(idx,4);

    %--------------------------------------------------------------------------
    %domestic hot water file - 10-min step width
    name=dir([path_load 'B_70_' setup.mfh '*.xlsx']); 
    [dhw_file,~,~] = xlsread(fullfile(path_load,name.name));
    save(fullfile(path_save, sprintf('dhw_raw.mat')),'dhw_file');
    
	%--------------------------------------------------------------------------
    %room by room heatload
    name=dir([path_load 'B_80_' setup.mfh '*.xlsx']);
    [win_num,win_txt,~] = xlsread(fullfile(path_load,name.name),'Fenster');
    [build_num,~,~] = xlsread(fullfile(path_load,name.name),'Gesamt'); %entire outer surface of building

    win_txt(1,:)=[]; %delete first row -> information are only needed in excel
    win_txt=cell2mat(win_txt(:,3)); %transformation of cell to char -> is needed to make comparison    
    
    % for the entire building
    orientation = ['N'; 'E'; 'S'; 'W']; %calculation of the values depending on their orientation
    build.window = []; %initialise structure array
    for i=2:5   %first column stores summation of all orientations
        idx=find(win_txt(:)==orientation(i-1));
        build.window(i)=sum(win_num(idx,2),1);
    end
    build.A_window(1)=sum(build.window(2:5));
    build.A_wall(1)=sum(build_num(1,:))-build.A_window(1); % room.wall stores only the values for the inner dimensions of the room - not the outer
    build.A_roof(1) = build_num(2,1)/cosd(geo.deg_roof);
    build.A_floor(1) = build_num(2,1);
    build.A_ceiling(1) = build_num(2,1);
     
    % for each room -> needed for calculation of the heatload room by room
	[wall,wall_txt,~] = xlsread(fullfile(path_load,name.name),'Wand');        
    [floor,~,~] = xlsread(fullfile(path_load,name.name),'Boden');
    [ceiling,~,~] = xlsread(fullfile(path_load,name.name),'Decke');
    [area,~,~] = xlsread(fullfile(path_load,name.name),'Flaeche'); %living area for each room

    room.floor = floor(:,2:3); % (:,2) = area; (:,3) = temperature correction factor (heatload)
    room.ceiling = ceiling(:,2:3); % (:,2) = area; (:,3) = temperature correction factor (heatload)
    room.area = area(:,2);
%     wall_txt(1,:)=[]; wall_txt=cell2mat(wall_txt(:,3)); % description see above - not needed yet -> solar heat gains only for windows!

    for i=1:max(win_num(:,1)) % no solar heat gains taken into account - therefore walls & windows for each room can be summed up regardless of their orientation
        idx=find(win_num(:,1)==i);
        room.window(i,1)=sum(win_num(idx,2),1); %finding the rooms and summing up the window surfaces
        room.window(i,2)=sum((win_num(idx,2).*win_num(idx,4)),1)/room.window(i,1);  %calculating the temperature correct factor for the heatload calculation -> done as a area weigthed factor
        
        idx=find(wall(:,1)==i);
        room.wall(i,1)=sum(wall(idx,2),1); %finding the rooms and summing up the wall surfaces
        room.wall(i,2)=sum((wall(idx,2).*wall(idx,4)),1)/room.wall(i,1);  %calculating the temperature correct factor for the heatload calculation -> done as a area weigthed factor
        room.wall(i,1)=room.wall(i)-room.window(i); %substracting the window surface of the wall surface because that wasn't done yet
    end
 
    room_data(:,1:2)=room.window(:,:);
    room_data(:,3:4)=room.wall(:,:); 
    room_data(:,5:6)=room.ceiling(:,:);
    room_data(:,7:8)=room.floor(:,:);
    room_data(:,9)=room.area(:,:);
    room_data(isnan(room_data)) = 0; %delete nan
      
    %only considering rooms with at least one outer wall for the heatload
    %calculation needed for the radiator dimensioning
    idx_heatload = sum(room_data(:,[1,3,5]),2) == 0;
    room_data(idx_heatload,:) = [];
    
    build.A_build = sum(room.area,1);
    
    save(fullfile(path_save, sprintf('room_data.mat')),'room_data');
    save(fullfile(path_save, sprintf('build_data.mat')),'build');
    save(fullfile(path_save, sprintf('win_data.mat')),'win_num');  
    
%--------------------------------------------------------------------------
    %parameter CO2-factor
    name=dir([path_load 'B_90_*.xlsx']); 
    [Amount,~,~] = xlsread(fullfile(path_load,name.name),'Data');
    [x1, ~] = find(Amount(:,1)==step.start);
    [x2, ~] = find(Amount(:,1)==step.end);
    co2.amount = Amount(x1:x2,:);
    save(fullfile(path_save, sprintf('co2.mat')),'co2');
    
%--------------------------------------------------------------------------
    %parameter energy costs
    name=dir([path_load 'B_100_*.xlsx']); 
    [el_num,~,~] = xlsread(fullfile(path_load,name.name),'Strom');
    [gas_num,~,~] = xlsread(fullfile(path_load,name.name),'Gas');
    energy(:,1) = el_num(x1:x2,1+setup.el);
    energy(:,2) = gas_num(x1:x2,1+setup.gas);
    save(fullfile(path_save, sprintf('energy.mat')),'energy');
    
%--------------------------------------------------------------------------
    %parameter CO2-limit
    name=dir([path_load 'B_110_*.xlsx']); 
    [num,~,~] = xlsread(fullfile(path_load,name.name),'data');
    [x1, ~] = find(num(:,1)==step.start);
    [x2, ~] = find(num(:,1)==step.end);
    co2limit = num(x1:x2,2)*build.A_build;
    co2budget = sum(num(x1:x2,2))*build.A_build;
    save(fullfile(path_save, sprintf('co2budget.mat')),'co2budget');
        save(fullfile(path_save, sprintf('co2limit.mat')),'co2limit');  
%% Data reordering
    heatload.T_heat_set = sh.T_heat_set;
    heatload.T_heat_lim = sh.T_heat_lim;
    heatload.rel_aer = sh.rel_aer;
    heatload.h_room = geo.h_room;
    heatload.A_build = sum(room.area,1);
    
    save(fullfile(path_save, sprintf('heatload.mat')),'heatload');

%% Data interpolation
    %weather_file
    data_file=Init_Interpolation(step.size,step.total,weather_file);
    weather_file=data_file;
    
    T_amb = weather_file(:,5); % external due to evaluation issues
    windowSize = 24*3600/step.size; %moving average filter for 24h
    T_amb_avg = filter(ones(1,windowSize)/windowSize,1,T_amb);
    T_brine = 4.918 * tanh(0.095*(T_amb_avg - 10.545)) + 8.261;
        
    %dhw_file -> converted in System_DHW
%     data_file=Init_Interpolation(step.size,step.total,dhw_file);
%     dhw_file=data_file;

    %occupation_file
    %figuring out the format of the internal heat gains -> timestamp has
    %to be on an hourly basis in the excel file
    %xxx(end,1) == 8760 -> year values // xxx(end,1) == 24 -> day values
    % adapting via repmat & figuring out the format of the internal heat gains
    occupation_file(:,2) = occupation_file(:,2)*build.A_build;
    quest=8760/occupation_file(end,1); 
    length=size(occupation_file,1);
    occupation_tmp=repmat(occupation_file,quest,1);
    occupation_tmp(:,1)=occupation_file(1,1):8760/(quest*length):8760; % new timestamp
    occupation_file=occupation_tmp;
    data_file=Init_Interpolation(step.size,step.total,occupation_file);
    occupation_file=data_file;

    save(fullfile(path_save, sprintf('weather_raw.mat')),'weather_file');
    save(fullfile(path_save, sprintf('T_amb.mat')),'T_amb');
    save(fullfile(path_save, sprintf('T_brine.mat')),'T_brine');
    save(fullfile(path_save, sprintf('occup_raw.mat')),'occupation_file');
end