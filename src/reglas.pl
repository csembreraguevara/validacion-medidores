:- encoding(utf8).
% ================================================================
%  PARADIGMA LÓGICO EN PROLOG (equivalente a logico.py)
%  Ejecutar en SWI-Prolog:  ?- [reglas].
% ================================================================

% ---- Hechos de ejemplo (datos ficticios) ----
% instalo(Operario, Suministro, Serie).
instalo(ana_torres,  '90000001', 'FA26090001').
instalo(ana_torres,  '90000002', 'FA26090002').
instalo(luis_quispe, '90000003', 'FA26090002').   % serie duplicada
instalo(luis_quispe, '90000004', 'FA26090010').   % serie de Ana
instalo(jose_ramos,  '90000005', 'FA26099999').   % nunca entregada

% entregada(Serie, Operario).
entregada('FA26090001', ana_torres).
entregada('FA26090002', ana_torres).
entregada('FA26090010', ana_torres).
entregada('FA26090011', luis_quispe).

% cuadrilla(Operario, Capataz).
cuadrilla(ana_torres,  capataz_norte).
cuadrilla(luis_quispe, capataz_norte).
cuadrilla(jose_ramos,  capataz_norte).

% ---- Reglas ----
serie_duplicada(S1, S2, Serie) :-
    instalo(_, S1, Serie), instalo(_, S2, Serie), S1 @< S2.

serie_de_otro(Op, Sum, Serie, Duenio) :-
    instalo(Op, Sum, Serie), entregada(Serie, Duenio), Op \= Duenio.

no_entregada(Sum, Serie) :-
    instalo(_, Sum, Serie), \+ entregada(Serie, _).

% RF10: serie entregada que sigue en poder del operario y no figura instalada
% en_poder(Serie, Operario, DiasDesdeEntrega).
en_poder('FA26090011', luis_quispe, 6).
en_poder('FA26090012', luis_quispe, 1).

alerta_perdida(Serie, Op, Dias) :-
    en_poder(Serie, Op, Dias), \+ instalo(_, _, Serie), Dias > 3.

capataz_de(Sum, Capataz) :-
    instalo(Op, Sum, _), cuadrilla(Op, Capataz).

% ---- Consultas de ejemplo ----
% ?- serie_duplicada(A, B, S).
% ?- serie_de_otro(Op, Sum, S, D).
% ?- no_entregada(Sum, S).
% ?- alerta_perdida(S, Op, D).
% ?- capataz_de('90000004', C).
