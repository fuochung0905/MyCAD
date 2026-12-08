;;; ============================================================================
;;; GenHeavyBuildingStress.lsp
;;; AutoLISP Stress-Test Generator for AutoCAD & MyCAD (100 MB - 500 MB DWG/DXF)
;;;
;;; Commands:
;;;   GEN_HEAVY_TOWER  - Tao toa nha nhieu tang bang 3DFACE + LINE + CIRCLE (entmakex)
;;;                      Tuong thich ca AutoCAD va MyCAD (ACadSharp/DXF/DWG).
;;;   GEN_HEAVY_SOLIDS - Tao toa nha nhieu tang bang 3DSOLID (vla-AddBox/Cylinder)
;;;                      Dat dung luong DWG 100-500 MB cuc nhanh trong AutoCAD.
;;; ============================================================================

(vl-load-com)

(defun _gh_begin_fast (/ oldEcho oldOs oldRegen)
  (setq *gh_old_echo* (getvar "CMDECHO"))
  (setq *gh_old_os*   (getvar "OSMODE"))
  (setq *gh_old_reg*  (getvar "REGENMODE"))
  (setvar "CMDECHO" 0)
  (setvar "OSMODE" 0)
  (setvar "REGENMODE" 0)
  (command "._UNDO" "_Control" "_None")
  (princ)
)

(defun _gh_end_fast ()
  (command "._UNDO" "_Control" "_All")
  (if *gh_old_reg*  (setvar "REGENMODE" *gh_old_reg*))
  (if *gh_old_os*   (setvar "OSMODE" *gh_old_os*))
  (if *gh_old_echo* (setvar "CMDECHO" *gh_old_echo*))
  (princ)
)

;;; Tao 1 mat 3DFACE nhanh bang entmakex
(defun _gh_3dface (p1 p2 p3 p4 layer color)
  (entmakex
    (list
      '(0 . "3DFACE")
      (cons 8 layer)
      (cons 62 color)
      (cons 10 p1)
      (cons 11 p2)
      (cons 12 p3)
      (cons 13 p4)
    )
  )
)

;;; Tao 1 hop bang 6 mat 3DFACE (tuong thich ca AutoCAD & MyCAD)
(defun _gh_box_faces (x0 y0 z0 dx dy dz layer color / x1 y1 z1 p000 p100 p110 p010 p001 p101 p111 p011)
  (setq x1 (+ x0 dx)
        y1 (+ y0 dy)
        z1 (+ z0 dz)
        p000 (list x0 y0 z0) p100 (list x1 y0 z0) p110 (list x1 y1 z0) p010 (list x0 y1 z0)
        p001 (list x0 y0 z1) p101 (list x1 y0 z1) p111 (list x1 y1 z1) p011 (list x0 y1 z1))
  (_gh_3dface p000 p100 p110 p010 layer color) ; bottom
  (_gh_3dface p001 p101 p111 p011 layer color) ; top
  (_gh_3dface p000 p100 p101 p001 layer color) ; front
  (_gh_3dface p100 p110 p111 p101 layer color) ; right
  (_gh_3dface p110 p010 p011 p111 layer color) ; back
  (_gh_3dface p010 p000 p001 p011 layer color) ; left
)

;;; Tao 1 LINE nhanh bang entmakex
(defun _gh_line (p1 p2 layer color)
  (entmakex
    (list
      '(0 . "LINE")
      (cons 8 layer)
      (cons 62 color)
      (cons 10 p1)
      (cons 11 p2)
    )
  )
)

;;; ----------------------------------------------------------------------------
;;; 1) GEN_HEAVY_TOWER: 3DFACE + LINE (DWG/DXF mo duoc tren ca AutoCAD & MyCAD)
;;;    Mac dinh: 40 tang x 20x20 o luoi = ~450,000 - 600,000+ entities (~120-200 MB DWG / ~300-450 MB DXF)
;;; ----------------------------------------------------------------------------
(defun c:GEN_HEAVY_TOWER (/ floors nx ny bayW floorH t0 f i j x y z cnt totalFaces)
  (setq floors (getint "\nSo tang <40>: "))
  (if (null floors) (setq floors 40))
  (setq nx (getint "\nSo nhip theo X <16>: "))
  (if (null nx) (setq nx 16))
  (setq ny (getint "\nSo nhip theo Y <16>: "))
  (if (null ny) (setq ny 16))

  (setq bayW 6.0 floorH 3.6 cnt 0)
  (setq totalFaces (* floors (+ (* nx ny 6) (* (1+ nx) (1+ ny) 6) (* nx ny 4))))
  (princ (strcat "\n[GEN_HEAVY_TOWER] Uoc tinh ~" (itoa totalFaces) " 3DFACE (~"
                 (itoa (/ (* totalFaces 240) 1048576)) " MB DWG / ~"
                 (itoa (/ (* totalFaces 520) 1048576)) " MB DXF)..."))

  (_gh_begin_fast)
  (setq t0 (getvar "MILLISECS"))

  (setq f 0)
  (while (< f floors)
    (setq z (* f floorH))

    ;; 1. San + Dam chia nho thanh o (tang so luong entity de test tai)
    (setq i 0)
    (while (< i nx)
      (setq j 0)
      (while (< j ny)
        (setq x (* i bayW) y (* j bayW))
        ;; Tam san
        (_gh_box_faces x y z (- bayW 0.25) (- bayW 0.25) 0.22 "STR_SLAB" 8)
        ;; Dam X + Dam Y
        (_gh_line (list x y (+ z 0.25)) (list (+ x bayW) y (+ z 0.25)) "STR_BEAM" 3)
        (_gh_line (list x y (+ z 0.25)) (list x (+ y bayW) (+ z 0.25)) "STR_BEAM" 3)
        (setq cnt (+ cnt 8))
        (setq j (1+ j))
      )
      (setq i (1+ i))
    )

    ;; 2. He cot tung tang
    (setq i 0)
    (while (<= i nx)
      (setq j 0)
      (while (<= j ny)
        (setq x (* i bayW) y (* j bayW))
        (_gh_box_faces (- x 0.25) (- y 0.25) (+ z 0.22) 0.50 0.50 (- floorH 0.22) "STR_COLUMN" 1)
        (setq cnt (+ cnt 6))
        (setq j (1+ j))
      )
      (setq i (1+ i))
    )

    (if (= (rem (1+ f) 5) 0)
      (princ (strcat "\n  Tang " (itoa (1+ f)) "/" (itoa floors) " - " (itoa cnt) " entities..."))
    )
    (setq f (1+ f))
  )

  (_gh_end_fast)
  (command "._ZOOM" "_E")
  (princ (strcat "\n[DONE] Da tao " (itoa cnt) " entities trong "
                 (itoa (- (getvar "MILLISECS") t0)) " ms."))
  (princ)
)

;;; ----------------------------------------------------------------------------
;;; 2) GEN_HEAVY_SOLIDS: ACIS 3DSOLID (vla-AddBox / vla-AddCylinder)
;;;    Moi 3DSOLID ~3 KB trong DWG -> 40,000 solids ~ 120 MB, 150,000 solids ~ 450 MB!
;;; ----------------------------------------------------------------------------
(defun c:GEN_HEAVY_SOLIDS (/ acad ms floors nx ny bayW floorH t0 f i j x y z cnt)
  (setq floors (getint "\nSo tang <50>: "))
  (if (null floors) (setq floors 50))
  (setq nx (getint "\nSo nhip X <16>: "))
  (if (null nx) (setq nx 16))
  (setq ny (getint "\nSo nhip Y <16>: "))
  (if (null ny) (setq ny 16))

  (setq bayW 6.0 floorH 3.6 cnt 0)
  (setq acad (vlax-get-acad-object))
  (setq ms (vla-get-ModelSpace (vla-get-ActiveDocument acad)))

  (_gh_begin_fast)
  (setq t0 (getvar "MILLISECS"))

  (setq f 0)
  (while (< f floors)
    (setq z (* f floorH))
    (setq i 0)
    (while (< i nx)
      (setq j 0)
      (while (< j ny)
        (setq x (* i bayW) y (* j bayW))
        ;; San + Cot + Tru tron MEP
        (vla-AddBox ms (vlax-3d-point (+ x (* 0.5 bayW)) (+ y (* 0.5 bayW)) (+ z 0.1)) (- bayW 0.2) (- bayW 0.2) 0.2)
        (vla-AddBox ms (vlax-3d-point x y (+ z (* 0.5 floorH))) 0.5 0.5 (- floorH 0.2))
        (vla-AddCylinder ms (vlax-3d-point (+ x 1.2) (+ y 1.2) (+ z (* 0.5 floorH))) 0.18 (- floorH 0.3))
        (setq cnt (+ cnt 3))
        (setq j (1+ j))
      )
      (setq i (1+ i))
    )
    (if (= (rem (1+ f) 5) 0)
      (princ (strcat "\n  Tang " (itoa (1+ f)) "/" (itoa floors) " - " (itoa cnt) " 3DSOLIDs..."))
    )
    (setq f (1+ f))
  )

  (_gh_end_fast)
  (command "._ZOOM" "_E")
  (princ (strcat "\n[DONE] Da tao " (itoa cnt) " 3DSOLIDs trong "
                 (itoa (- (getvar "MILLISECS") t0)) " ms. Hay SAVE de xem dung luong DWG!"))
  (princ)
)

(princ "\nDa nap GenHeavyBuildingStress.lsp! Go GEN_HEAVY_TOWER hoac GEN_HEAVY_SOLIDS de chay.")
(princ)
