function Init_Heatload(path_save)

% Data import
    load(fullfile(path_save, sprintf('heatload.mat')),'heatload');
    load(fullfile(path_save, sprintf('room_data.mat')),'room_data');
    load(fullfile(path_save, sprintf('initial.mat')),'init');

%--------------------------------------------------------------------------      
% Heatload calculation
    dT_nom = heatload.T_heat_set - heatload.T_amb_nom_max;
    heatload_room=zeros(size(room_data,1),1);

    for i=1:size(heatload_room,1) %room by room calculation
        Qloss_trans=0;
        for j=1:4 % j = window - wall - ceiling - floor
            k = j*2; %first entry: area // second entry: temperature correction factor
            Qloss_trans = Qloss_trans + room_data(i,k-1)*room_data(i,k)*init.input(j)*dT_nom;
        end
        Qloss_vent = room_data(i,9)*heatload.h_room*heatload.rel_aer*0.34*dT_nom; %room_data(i,9) = area
        heatload_room(i) = Qloss_trans+Qloss_vent;
    end
    init.input(6) = ceil(sum(heatload_room(:))/(2.5*10^3))*2.5*10^3; %heatload gas boiler!
    save(fullfile(path_save, sprintf('initial.mat')),'init');
end